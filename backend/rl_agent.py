"""
rl_agent.py — Nạp Q-table đã train offline, chọn action, fine-tune online bằng dữ liệu thật.
Dùng lại đúng discretize()/perceived_temperature()/EnvConfig từ fan_env.py để đảm bảo khớp
100% giữa lúc train (train_qlearning.py) và lúc chạy thật (mqtt_service.py).
"""
import os
import numpy as np

from fan_env import EnvConfig, discretize, perceived_temperature
from config import (
    COMFORT_TARGET_C, FAN_LEVELS, Q_TABLE_PATH,
    FINETUNE_ALPHA, FINETUNE_GAMMA, SAVE_EVERY,
)

cfg = EnvConfig()
assert len(FAN_LEVELS) == cfg.n_fan_levels, (
    "config.FAN_LEVELS phải có đúng số phần tử bằng EnvConfig.n_fan_levels trong fan_env.py"
)

_here = os.path.dirname(os.path.abspath(__file__))
_qtable_path = os.path.join(_here, Q_TABLE_PATH)

if os.path.exists(_qtable_path):
    q_table = np.load(_qtable_path)
    print(f"[rl_agent] Nạp Q-table: {_qtable_path}  (shape={q_table.shape})")
else:
    q_table = np.zeros((cfg.error_bins * cfg.gap_bins, cfg.n_fan_levels))
    print(f"[rl_agent] KHÔNG thấy {_qtable_path} — dùng Q-table rỗng. "
          f"Chạy train_qlearning.py trước để có policy tốt hơn khởi đầu.")

_update_count = 0


def encode_state_and_reward(indoor_t: float, indoor_rh: float, outdoor_t: float):
    """1 lần đọc cảm biến -> (state_index, reward)."""
    perceived = perceived_temperature(indoor_t, indoor_rh)
    error = perceived - COMFORT_TARGET_C
    gap = COMFORT_TARGET_C - outdoor_t
    e_bin = discretize(error, cfg.error_min, cfg.error_max, cfg.error_bins)
    g_bin = discretize(gap, cfg.gap_min, cfg.gap_max, cfg.gap_bins)
    state = e_bin * cfg.gap_bins + g_bin
    reward = -abs(error) + (cfg.comfort_bonus if abs(error) <= cfg.comfort_deadband else 0.0)
    return state, reward, perceived


def best_action_index(state: int) -> int:
    return int(np.argmax(q_table[state]))


def speed_to_nearest_index(speed: int) -> int:
    """Map 1 giá trị % bất kỳ (kể cả do người dùng gõ tay qua API, không nhất thiết
    khớp đúng FAN_LEVELS) về action index gần nhất trong bảng Q."""
    return min(range(len(FAN_LEVELS)), key=lambda i: abs(FAN_LEVELS[i] - speed))


def index_to_speed(action_idx: int) -> int:
    return FAN_LEVELS[action_idx]


def update(last_state: int, last_action_idx: int, reward: float, new_state: int) -> None:
    """TD update off-policy — học được từ MỌI action thật đã xảy ra, kể cả lúc MANUAL,
    vì Q-learning không cần action đó do chính policy hiện tại chọn ra."""
    global _update_count
    best_next = np.max(q_table[new_state])
    td_error = (reward + FINETUNE_GAMMA * best_next) - q_table[last_state, last_action_idx]
    q_table[last_state, last_action_idx] += FINETUNE_ALPHA * td_error
    _update_count += 1
    if _update_count % SAVE_EVERY == 0:
        np.save(_qtable_path, q_table)
        print(f"[rl_agent] Đã lưu {_qtable_path} sau {_update_count} lần cập nhật online")
