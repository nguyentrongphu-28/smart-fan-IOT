"""
fan_env.py — Môi trường mô phỏng cho bài toán RL điều khiển quạt (CHỈ thermal comfort)
=======================================================================================
Mục tiêu: giữ "nhiệt độ cảm nhận" trong phòng gần với target cố định (config.COMFORT_TARGET_C),
bằng cách chọn mức quạt phù hợp.

State — CHỈ 2 con số, để dễ giải thích và bảng Q nhỏ:
    error_bin : đang lệch target bao nhiêu (perceived_temp - target)
    gap_bin   : ngoài trời mát hơn target bao nhiêu (target - outdoor_temp)

Dùng SỐ TƯƠNG ĐỐI (không phải nhiệt độ tuyệt đối) — bảng Q nhỏ (7x7=49 ô) và học 1 lần
là dùng được cho mọi target khác nhau (dù project này để target cố định).

Action: mức quạt rời rạc, ánh xạ sang % thật gửi cho ESP32 qua config.FAN_LEVELS
        (mặc định [0, 25, 50, 75, 100] — khớp firmware code.ino nhận "0".."100").

Vật lý mô phỏng (first-order thermal model, có 1 điểm cân bằng ổn định cho MỖI mức quạt):
    T_can_bang(fan) = outdoor + (1 - fan/max) * heat_gain
    T(t+1) = T(t) + (T_can_bang - T(t)) * response_rate + nhiễu

    fan=0   → T_can_bang cao nhất (quạt không đối kháng nhiệt)
    fan=max → T_can_bang = outdoor (quạt chỉ thông gió, không phải máy lạnh, không mát
                                     hơn outdoor được — giới hạn vật lý thật)

Reward: r = -|perceived - target|, cộng bonus nhỏ nếu vào trong deadband quanh target.
"""

from __future__ import annotations
import dataclasses
import random
from typing import Optional, Sequence, Tuple


@dataclasses.dataclass
class EnvConfig:
    # --- Vật lý ---
    box_thermal_response: float = 0.05
    heat_gain_c: float = 7.0
    humidity_leak_rate: float = 0.30
    fan_dehumidify_gain: float = 0.9
    process_noise_temp: float = 0.05
    process_noise_humid: float = 0.4

    # --- Action ---
    n_fan_levels: int = 5               # phải khớp len(config.FAN_LEVELS)

    # --- Discretize state ---
    error_min: float = -8.0
    error_max: float = 8.0
    error_bins: int = 7
    gap_min: float = -8.0
    gap_max: float = 8.0
    gap_bins: int = 7

    # --- Comfort ---
    comfort_deadband: float = 0.4
    comfort_bonus: float = 0.5

    # --- Episode (chỉ dùng lúc train mô phỏng) ---
    steps_per_episode: int = 150
    step_seconds: float = 30.0          # nhịp ra quyết định giả định lúc train

    # --- target cố định lúc chạy thật, nhưng vẫn random hoá lúc TRAIN để policy tổng quát
    #     hoá tốt hơn (không "học thuộc" đúng 1 giá trị target duy nhất) ---
    target_min: float = 24.0
    target_max: float = 29.0


def perceived_temperature(temp_c: float, rh_percent: float) -> float:
    return (
        -4.391976
        + 0.0198197 * rh_percent
        + 0.526359 * temp_c
        + 0.00730271 * rh_percent * temp_c
        + 2.4315e-4 * rh_percent**2
        - 2.58101e-5 * temp_c * rh_percent**2
    )

def discretize(value: float, vmin: float, vmax: float, n_bins: int) -> int:
    clamped = min(max(value, vmin), vmax)
    idx = int((clamped - vmin) / (vmax - vmin) * n_bins)
    return min(idx, n_bins - 1)


class ThermalComfortFanEnv:
    """Environment kiểu Gym cổ điển: reset() -> state, step(action) -> (state, reward, done, info)."""

    def __init__(
        self,
        config: Optional[EnvConfig] = None,
        outdoor_series: Optional[Sequence[Tuple[float, float]]] = None,
        seed: Optional[int] = None,
    ):
        self.cfg = config or EnvConfig()
        self.outdoor_series = list(outdoor_series) if outdoor_series else None
        self.rng = random.Random(seed)

        self.n_states = self.cfg.error_bins * self.cfg.gap_bins
        self.n_actions = self.cfg.n_fan_levels

        self._temp_c = 0.0
        self._rh = 0.0
        self._target_c = 0.0
        self._outdoor_temp = 0.0
        self._outdoor_rh = 0.0
        self._t_step = 0
        self._outdoor_cursor = 0

    def reset(self) -> int:
        cfg = self.cfg
        self._t_step = 0
        self._target_c = self.rng.uniform(cfg.target_min, cfg.target_max)

        if self.outdoor_series:
            self._outdoor_cursor = self.rng.randrange(len(self.outdoor_series))
            t, rh = self.outdoor_series[self._outdoor_cursor % len(self.outdoor_series)]
            self._outdoor_temp, self._outdoor_rh = t, rh
        else:
            self._outdoor_temp = self.rng.uniform(cfg.target_min - 5.0, cfg.target_max - 1.0)
            self._outdoor_rh = self.rng.uniform(55.0, 90.0)

        self._temp_c = self.rng.uniform(cfg.target_min - 4, cfg.target_max + 6)
        self._rh = self.rng.uniform(45.0, 85.0)
        return self._encode_state()

    def step(self, action: int) -> Tuple[int, float, bool, dict]:
        assert 0 <= action < self.cfg.n_fan_levels, f"action {action} out of range"
        cfg = self.cfg
        fan_frac = action / (cfg.n_fan_levels - 1)

        equilibrium = self._outdoor_temp + (1.0 - fan_frac) * cfg.heat_gain_c
        self._temp_c += (equilibrium - self._temp_c) * cfg.box_thermal_response
        self._temp_c += self.rng.gauss(0.0, cfg.process_noise_temp)

        pull_humid = cfg.humidity_leak_rate + fan_frac * cfg.fan_dehumidify_gain
        self._rh += (self._outdoor_rh - self._rh) * pull_humid
        self._rh += self.rng.gauss(0.0, cfg.process_noise_humid)
        self._rh = min(max(self._rh, 0.0), 100.0)

        if self.outdoor_series:
            self._outdoor_cursor += 1
            t, rh = self.outdoor_series[self._outdoor_cursor % len(self.outdoor_series)]
            self._outdoor_temp, self._outdoor_rh = t, rh

        self._t_step += 1
        reward = self._reward()
        done = self._t_step >= cfg.steps_per_episode
        info = {
            "temp_c": self._temp_c,
            "rh": self._rh,
            "perceived_c": perceived_temperature(self._temp_c, self._rh),
            "target_c": self._target_c,
            "outdoor_temp_c": self._outdoor_temp,
        }
        return self._encode_state(), reward, done, info

    def _reward(self) -> float:
        cfg = self.cfg
        error = perceived_temperature(self._temp_c, self._rh) - self._target_c
        r = -abs(error)
        if abs(error) <= cfg.comfort_deadband:
            r += cfg.comfort_bonus
        return r

    def _encode_state(self) -> int:
        cfg = self.cfg
        error = perceived_temperature(self._temp_c, self._rh) - self._target_c
        gap = self._target_c - self._outdoor_temp
        e_bin = discretize(error, cfg.error_min, cfg.error_max, cfg.error_bins)
        g_bin = discretize(gap, cfg.gap_min, cfg.gap_max, cfg.gap_bins)
        return e_bin * cfg.gap_bins + g_bin


if __name__ == "__main__":
    c = EnvConfig()
    tau = 1.0 / c.box_thermal_response
    print(f"Time-constant: {tau:.0f} step ({tau * c.step_seconds / 60:.1f} phút)")
    print(f"Số state: {c.error_bins * c.gap_bins}  |  Số action: {c.n_fan_levels}")
