"""
experiment3_max_profit.py
=========================
「1ヶ月で最大の利益を出す」= レバレッジを上げる、という発想が
何を生むかをモンテカルロで定量化する。

2ケースを比較:
  A. no_edge   : 優位性ゼロ（コスト込みの現実。前回検証のBTCはこれ以下）
  B. small_edge: 年率Sharpe=1.0 の "本物の小さな優位性があった" と仮定した楽観ケース

各レバレッジ水準で 1ヶ月(=21営業日 or 504時間足相当を日次21本に簡略化)を
20万回シミュレートし、結果の分布を出す。
教訓: 優位性が無ければレバは破産を早めるだけ。優位性があっても
"最大利益"を狙う高レバは最適点を越えて成長率を下げ破産確率を上げる(ケリー基準)。
"""
import numpy as np

rng = np.random.default_rng(7)
N_SIM = 200_000
DAYS = 21                      # 1ヶ月の営業日
DAILY_VOL = 0.02               # 1日2%の標準偏差(株/指数の現実的な水準)

def simulate(edge_sharpe_annual, leverage):
    # 年率シャープから1日あたりの期待リターンを逆算
    mu_daily = edge_sharpe_annual * DAILY_VOL / np.sqrt(252)
    # 日次リターン (レバ適用) ; -100%で破産(クリップ)
    rets = rng.normal(mu_daily, DAILY_VOL, size=(N_SIM, DAYS)) * leverage
    rets = np.clip(rets, -1.0, None)          # 1日で-100%以下は破産=全損
    equity = np.prod(1 + rets, axis=1)
    return equity

def report(name, edge):
    print("\n" + "=" * 70)
    print(f"  ケース: {name} (年率Sharpe={edge})  1ヶ月後の資産倍率の分布")
    print("=" * 70)
    print(f"  {'レバ':>4} | {'中央値':>8} | {'平均':>8} | {'損失確率':>8} | "
          f"{'半減確率':>8} | {'95%点(上振れ)':>12}")
    for lev in [1, 2, 3, 5, 10, 20, 50]:
        eq = simulate(edge, lev)
        median = np.median(eq)
        mean = np.mean(eq)
        p_loss = np.mean(eq < 1.0)
        p_half = np.mean(eq < 0.5)         # 資産半減以下
        p95 = np.percentile(eq, 95)
        print(f"  {lev:>3}x | {median:>7.2f}x | {mean:>7.2f}x | "
              f"{p_loss*100:>6.1f}% | {p_half*100:>6.1f}% | {p95:>10.2f}x")

if __name__ == "__main__":
    report("A. 優位性ゼロ(現実)", 0.0)
    report("B. 本物の優位性あり(楽観: 年Sharpe=1.0)", 1.0)
    print("\n読み方:")
    print(" ・平均(期待値)が伸びても、中央値(=ほとんどの人の現実)は沈む = 一部の大当たりが平均を吊り上げる宝くじ構造。")
    print(" ・優位性ゼロでは、レバを上げるほど中央値が下がり破産確率が上がる(期待値も≦1)。")
    print(" ・優位性があっても、ある点(ケリー)を越えてレバを上げると成長率は低下し破産が急増する。")
