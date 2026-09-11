"""
train_qlearning.py — Train Q-table OFFLINE bằng mô phỏng (fan_env.py), làm điểm khởi đầu
tốt trước khi fine-tune online bằng dữ liệu MQTT thật (xem rl_agent.py).

Chạy:  python train_qlearning.py [--episodes 8000]
Kết quả lưu thẳng vào backend/q_table.npy — rl_agent.py sẽ tự nạp khi service khởi động.
"""
import argparse
import numpy as np

from fan_env import EnvConfig, ThermalComfortFanEnv


def train(episodes: int, alpha: float, gamma: float, seed: int = 0) -> np.ndarray:
    cfg = EnvConfig()
    env = ThermalComfortFanEnv(cfg, seed=seed)
    q = np.zeros((env.n_states, env.n_actions))
    epsilon = 0.9
    rng = np.random.default_rng(seed)

    for ep in range(episodes):
        state = env.reset()
        done = False
        while not done:
            if rng.random() < epsilon:
                action = int(rng.integers(env.n_actions))
            else:
                action = int(np.argmax(q[state]))
            next_state, reward, done, _ = env.step(action)
            best_next = np.max(q[next_state])
            q[state, action] += alpha * (reward + gamma * best_next - q[state, action])
            state = next_state
        epsilon = max(0.05, epsilon * 0.999)
        if episodes >= 10 and ep % (episodes // 10) == 0:
            print(f"episode {ep}/{episodes}  epsilon={epsilon:.2f}")

    return q


def evaluate(q: np.ndarray, episodes: int = 100, seed: int = 999) -> None:
    cfg = EnvConfig()
    env = ThermalComfortFanEnv(cfg, seed=seed)
    errors = []
    for _ in range(episodes):
        state = env.reset()
        done = False
        while not done:
            action = int(np.argmax(q[state]))
            state, reward, done, info = env.step(action)
            errors.append(abs(info["perceived_c"] - info["target_c"]))
    errors = np.array(errors)
    print(f"\nĐánh giá trên {episodes} episode (không random exploration):")
    print(f"  sai số trung bình : {errors.mean():.2f}°C")
    print(f"  sai số trung vị   : {np.median(errors):.2f}°C")
    print(f"  %% trong 1°C target: {(errors <= 1.0).mean()*100:.0f}%%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", type=int, default=8000)
    parser.add_argument("--alpha", type=float, default=0.15)
    parser.add_argument("--gamma", type=float, default=0.85)
    parser.add_argument("--out", type=str, default="q_table.npy")
    args = parser.parse_args()

    q = train(args.episodes, args.alpha, args.gamma)
    np.save(args.out, q)
    print(f"\nĐã lưu: {args.out}  (shape={q.shape})")
    evaluate(q)
