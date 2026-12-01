"""team_build.py / mkgraph2.py の拡張版（ポケモンチャンピオンズ等のメガ 2 枠構築向け）。

元のロジック:
  - 6 体をノード、シナジー（補完関係）をエッジとするグラフで構築を表す
  - 3 体選出 20 通りのうち、選出内のエッジが 2 本の選出（3 体が鎖でつながる）を数える（count2edge）
  - 分配関数 Z = Σ 2^(βE) / 2^(2β) で選出の多様性を見る（calcZ）

拡張点:
  1. 「同時に選出しない組み合わせ」（メガ 2 体など）を含む選出を除外して数える
     → メガ 2 枠なら有効選出は 16 通り
  2. 6x6 の対称なシナジー行列（0〜1 の実数）としきい値を受け取る
  3. pygame の代わりに matplotlib で同じ六角形配置の PNG を出力（matplotlib は任意）
  4. 最小エッジ数（5 本）での最適形を総当たりで確認する関数

結論（メガ 2 枠・エッジ 5 本の場合）:
  - メガを中心にしたスター型 = 6/16
  - 両メガとつながる非メガ（ハブ）を中心にしたスター型 = 9/16（最大）
  → メガを同時に出さない構築では「両メガとシナジーを持つ非メガのハブ」を置くのが効率的

使い方:
  python3 synergy_mega.py              # 最小構成の総当たり結果を表示
  python3 synergy_mega.py team.json    # {"names":[...6], "synergy":[[...6]...], "thr":0.35,
                                       #  "no_coselect":[[0,1]], "graph":"out.png"}
"""
from __future__ import annotations

import itertools
import json
import sys

ALL_SELECTIONS = list(itertools.combinations(range(6), 3))


def valid_selections(no_coselect=((0, 1),)):
    ng = {frozenset(p) for p in no_coselect}
    return [s for s in ALL_SELECTIONS
            if not any(frozenset(p) in ng for p in itertools.combinations(s, 2))]


def edges_from_matrix(syn, thr):
    return {(i, j) for i in range(6) for j in range(i) if syn[i][j] >= thr}


def calc_e(sel, edges):
    return sum(1 for a, b in itertools.combinations(sorted(sel, reverse=True), 2) if (a, b) in edges)


def count2edge(edges, sels):
    return sum(1 for s in sels if calc_e(s, edges) == 2)


def calc_z(beta, edges, sels):
    return sum(2 ** (beta * calc_e(s, edges)) for s in sels) / 2 ** (2 * beta)


def best_minimal_structures(n_edges=5, no_coselect=((0, 1),)):
    """エッジ n 本で count2edge を最大にする形を総当たりで探す（ノード 0,1 = メガ）。"""
    sels = valid_selections(no_coselect)
    pairs = [(i, j) for i in range(6) for j in range(i) if frozenset((i, j)) not in {frozenset(p) for p in no_coselect}]
    best, shapes = -1, []
    for es in itertools.combinations(pairs, n_edges):
        c = count2edge(set(es), sels)
        if c > best:
            best, shapes = c, [es]
        elif c == best:
            shapes.append(es)
    return best, len(sels), shapes



def _jp_font():
    """日本語を表示できるフォントを探す（見つからなければ None）。"""
    from matplotlib import font_manager
    keys = ('ipag', 'ipaexg', 'notosanscjk', 'notosansjp', 'hiragino', 'yugoth', 'meiryo', 'msgothic', 'takao', 'japanese')
    for f in font_manager.findSystemFonts():
        low = f.lower().replace(' ', '').replace('-', '').replace('_', '')
        if any(k in low for k in keys):
            return font_manager.FontProperties(fname=f)
    return None

def draw(names, syn, thr, path, title=''):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    pos = [(400, 40), (525, 257), (400, 473), (150, 473), (25, 257), (150, 40)]  # mkgraph2.py と同じ
    font = _jp_font()
    fig, ax = plt.subplots(figsize=(7, 6), dpi=150)
    for i in range(6):
        for j in range(i):
            if syn[i][j] >= thr:
                (x1, y1), (x2, y2) = pos[i], pos[j]
                ax.plot([x1, x2], [-y1, -y2], color='#333', lw=1.5 + 4 * (syn[i][j] - thr))
    for k, (x, y) in enumerate(pos):
        ax.scatter([x], [-y], s=900, color='#e05050', zorder=3)
        ax.text(x, -y - 48, names[k], ha='center', va='top', fontsize=11, fontproperties=font)
        ax.text(x, -y, str(k), ha='center', va='center', color='white', fontsize=10, zorder=4)
    ax.set_title(title, fontproperties=font)
    ax.axis('off')
    ax.set_xlim(-60, 610)
    ax.set_ylim(-560, 40)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main(argv):
    if len(argv) < 2:
        sels = valid_selections()
        star_mega = {(1, 0), (2, 0), (3, 0), (4, 0), (5, 0)}
        star_hub = {(2, 0), (2, 1), (3, 2), (4, 2), (5, 2)}
        print(f'有効選出（メガ 0,1 を同時に出さない）: {len(sels)} 通り')
        print(f'メガ中心のスター型: count2edge = {count2edge(star_mega, sels)}')
        print(f'非メガ(2)中心のスター型: count2edge = {count2edge(star_hub, sels)}')
        for n in range(4, 10):
            best, total, shapes = best_minimal_structures(n)
            print(f'エッジ {n} 本: 最大 {best}/{total}（{len(shapes)} 形）')
        return 0
    d = json.load(open(argv[1], encoding='utf-8'))
    thr = d.get('thr', 0.5)
    sels = valid_selections(d.get('no_coselect', [(0, 1)]))
    edges = edges_from_matrix(d['synergy'], thr)
    print(json.dumps({
        'valid_selections': len(sels),
        'count2edge': count2edge(edges, sels),
        'count3edge': sum(1 for s in sels if calc_e(s, edges) == 3),
        'Z(beta=1)': calc_z(1, edges, sels),
        'selections': sorted(([calc_e(s, edges), [d['names'][k] for k in s]] for s in sels), key=lambda r: -r[0]),
    }, ensure_ascii=False, indent=1))
    if d.get('graph'):
        draw(d['names'], d['synergy'], thr, d['graph'], d.get('title', ''))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
