import random
import base64
from pathlib import Path

import streamlit as st
from PIL import Image
import streamlit.components.v1 as components

# =========================
# 基本設定
# =========================
st.set_page_config(page_title="サイバーシューティング", page_icon="🎮")

ROWS = 3          # 上・中・下の3行
COLS = 6          # 横マス数
MAX_LIFE = 3      # プレイヤーHP
SPAWN_PROB = 0.6  # 敵出現確率（1ターンごと）
RARE_PROB = 0.2   # レア敵になる確率

IMAGE_DIR = Path("images")


# =========================
# 背景をCSSで設定
# =========================
def set_background():
    bg_path = IMAGE_DIR / "bg.png"
    if bg_path.exists():
        with open(bg_path, "rb") as f:
            data = f.read()
        encoded = base64.b64encode(data).decode()

        st.markdown(
            f"""
            <style>
            .stApp {{
                background-image: url("data:image/png;base64,{encoded}");
                background-size: cover;
                background-position: center;
                background-attachment: fixed;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )


set_background()

# =========================
# 文字色・ボタンの見た目を調整
# =========================
st.markdown(
    """
    <style>
    /* 全体の文字を白に */
    .stApp, .stMarkdown, p, body, span, div {
        color: white !important;
    }

    /* ボタンのスタイル */
    .stButton>button {
        color: white !important;                           /* ボタン文字色 */
        background-color: rgba(0, 0, 0, 0.75) !important;  /* 背景色 */
        border: 1px solid #ffffff !important;              /* 白い枠線 */
    }
    </style>
    """,
    unsafe_allow_html=True
)


# =========================
# 画像読み込み
# =========================
def load_image(name: str):
    path = IMAGE_DIR / name
    if path.exists():
        return Image.open(path)
    return None


player_img = load_image("player.png")
enemy_img = load_image("enemy.png")
enemy_rare_img = load_image("enemy_rare.png")
bullet_img = load_image("bullet.png")        # 今は未使用でもOK
explosion_img = load_image("explosion.png")


# =========================
# ゲーム状態の初期化
# =========================
def init_game():
    st.session_state.player_row = 1  # 真ん中スタート
    st.session_state.enemies = []    # {"row": int, "col": int, "hp": int, "rare": bool}
    st.session_state.explosions = [] # {"row": int, "col": int}
    st.session_state.score = 0
    st.session_state.life = MAX_LIFE
    st.session_state.turn = 0
    st.session_state.message = "ゲーム開始！"
    st.session_state.game_over = False


if "player_row" not in st.session_state:
    init_game()


# =========================
# 敵生成
# =========================
def spawn_enemy():
    if random.random() > SPAWN_PROB:
        return

    row = random.randint(0, ROWS - 1)
    col = COLS - 1  # 一番右から出現
    is_rare = random.random() < RARE_PROB
    hp = 2 if is_rare else 1

    st.session_state.enemies.append(
        {"row": row, "col": col, "hp": hp, "rare": is_rare}
    )


# =========================
# ショット処理
# =========================
def shoot():
    player_row = st.session_state.player_row
    enemies = st.session_state.enemies
    if not enemies:
        st.session_state.message = "ショット！…でも敵はいなかった。"
        return

    # 同じ行にいる敵を探す（プレイヤーに一番近い＝colが小さいもの）
    same_row_enemies = [e for e in enemies if e["row"] == player_row]
    if not same_row_enemies:
        st.session_state.message = "ショット！外れちゃった…。"
        return

    target = min(same_row_enemies, key=lambda e: e["col"])

    # ダメージ
    target["hp"] -= 1

    # 爆発演出用
    st.session_state.explosions.append({"row": target["row"], "col": target["col"]})

    if target["hp"] <= 0:
        # 撃破
        st.session_state.enemies.remove(target)
        gain = 30 if target["rare"] else 10
        st.session_state.score += gain
        st.session_state.message = f"命中！{gain}ポイント獲得！"
    else:
        # レア敵に1発だけ当てた場合
        st.session_state.message = "命中！でもまだ敵は残っている…！"


# =========================
# 敵の移動＆ダメージ処理
# =========================
def move_enemies():
    if st.session_state.game_over:
        return

    new_enemies = []
    life_loss = 0

    for e in st.session_state.enemies:
        e["col"] -= 1
        if e["col"] < 0:
            # 画面左まで到達 → ダメージ
            life_loss += 1
        else:
            new_enemies.append(e)

    st.session_state.enemies = new_enemies
    if life_loss > 0:
        st.session_state.life -= life_loss
        st.session_state.message += f" / 敵が突破…{life_loss}ダメージ！"

    if st.session_state.life <= 0:
        st.session_state.life = 0
        st.session_state.game_over = True
        st.session_state.message = "ゲームオーバー…もう一度挑戦しよう！"


# =========================
# 1ターン進める
# =========================
def next_turn(action: str):
    if st.session_state.game_over:
        return

    # 前ターンの爆発表示をリセット
    st.session_state.explosions = []

    # プレイヤー行動
    if action == "up":
        if st.session_state.player_row > 0:
            st.session_state.player_row -= 1
        st.session_state.message = "上に移動！"
    elif action == "down":
        if st.session_state.player_row < ROWS - 1:
            st.session_state.player_row += 1
        st.session_state.message = "下に移動！"
    elif action == "shoot":
        shoot()
    else:
        st.session_state.message = "様子をうかがっている…"

    # 敵の移動
    move_enemies()

    # 新しい敵を生成
    if not st.session_state.game_over:
        spawn_enemy()

    st.session_state.turn += 1


# =========================
# UI描画（上部ステータス）
# =========================
st.title("🔫 サイバー・ミニシューティング")

st.subheader("ステータス")
st.write(f"ターン: {st.session_state.turn}")
st.write(f"スコア: {st.session_state.score}")
st.write(f"ライフ: {'❤️' * st.session_state.life}{'🖤' * (MAX_LIFE - st.session_state.life)}")
st.write(f"メッセージ: {st.session_state.message}")

st.markdown("---")

# =========================
# 操作ボタン
# =========================
action = None
col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("上へ"):
        action = "up"

with col2:
    if st.button("下へ"):
        action = "down"

with col3:
    if st.button("ショット"):
        action = "shoot"

with col4:
    if st.button("ターン"):
        action = "none"

# =========================
# キーボード操作（JSでボタンをクリック）
# =========================
components.html(
    """
    <script>
    (function() {
        // 二重登録防止
        if (window.__shootingKeybindsInit) return;
        window.__shootingKeybindsInit = true;

        function findButton(label) {
            const doc = window.parent.document || document;
            const buttons = doc.querySelectorAll('button');
            return Array.from(buttons).find(b => b.innerText.trim().includes(label));
        }

        document.addEventListener('keydown', function(e) {
            const key = e.key.toLowerCase();
            let label = null;

            if (key === 'w') {
                label = '上へ';
            } else if (key === 's') {
                label = '下へ';
            } else if (key === 'j' || key === ' ') {
                label = 'ショット';
            } else if (key === 'd' || key === 'n') {
                label = 'ターン';
            }

            if (!label) return;
            const btn = findButton(label);
            if (btn) {
                btn.click();
            }
        });
    })();
    </script>
    """,
    height=0,
    width=0
)

# =========================
# リスタート処理
# =========================
if st.session_state.game_over:
    if st.button("リスタート"):
        init_game()
        st.stop()

# ボタン操作があった場合だけターンを進める
if action is not None:
    next_turn(action)

st.markdown("---")
st.subheader("フィールド")

# =========================
# フィールド描画
# =========================
for r in range(ROWS):
    cols = st.columns(COLS)
    for c in range(COLS):
        cell = cols[c]

        img_to_show = None
        img_width = 80
        text_to_show = ""

        # 爆発判定
        exploded_here = any(
            ex["row"] == r and ex["col"] == c for ex in st.session_state.explosions
        )

        # そのマスの敵（1体だけ）
        enemy_here = None
        for e in st.session_state.enemies:
            if e["row"] == r and e["col"] == c:
                enemy_here = e
                break

        # プレイヤーがこのマスにいるか
        player_here = (st.session_state.player_row == r and c == 0)

        # 優先順位：爆発 > プレイヤー > 敵
        if exploded_here and explosion_img:
            img_to_show = explosion_img
            img_width = 120  # 爆発は派手に
        elif player_here and player_img:
            img_to_show = player_img
            img_width = 100  # 自機は大きめ
        elif enemy_here:
            if enemy_here["rare"] and enemy_rare_img:
                img_to_show = enemy_rare_img
                img_width = 100  # レア敵も大きめ
            elif enemy_img:
                img_to_show = enemy_img
                img_width = 80   # 通常敵
            else:
                text_to_show = "👾"
        elif player_here and not player_img:
            text_to_show = "🚀"

        with cell:
            if img_to_show is not None:
                st.image(img_to_show, width=img_width)
            else:
                st.write(text_to_show or "　")  # 全角スペースで空白

st.markdown("---")
st.caption("w:上 / s:下 / j or Space:ショット / d or n:ターン進行。レア敵は固いけどスコア高め💎")
