import pygame
import sys
import random
from math import atan2, cos, sin

# ----------------------------
# CONFIG
# ----------------------------
WIDTH, HEIGHT = 900, 720
BOARD_SIZE = 10             # 10x10
CELL = 56                   # pixel size of one square
MARGIN = 24                 # margin around board
TOP_OFFSET = 64             # leave space for UI
FPS = 60

NUM_PLAYERS = 4             # set 3 or 4
REQUIRE_EXACT_FINISH = True # must land exactly on 100
DICE_ANIM_FRAMES = 18       # number of frames to "roll" the die
DICE_ANIM_SPEED = 2         # ticks/frame for animation pacing

# Snakes & ladders mapping
LADDERS = {
    2: 38, 7: 14, 8: 31, 15: 26, 21: 42, 28: 84,
    36: 44, 51: 67, 71: 91, 78: 98
}
SNAKES = {
    16: 6, 46: 25, 49: 11, 62: 19, 64: 60, 74: 53,
    89: 68, 92: 88, 95: 75, 99: 80
}

PLAYER_COLORS = [(236, 72, 153), (59, 130, 246), (34, 197, 94), (234, 179, 8)]

# ----------------------------
# PYGAME SETUP
# ----------------------------
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snakes & Ladders (Pygame)")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("arial", 18)
BIG = pygame.font.SysFont("arial", 28, bold=True)

# Board rect (left, top, width, height)
BOARD_W = CELL * BOARD_SIZE
BOARD_H = CELL * BOARD_SIZE
BOARD_RECT = pygame.Rect(MARGIN, TOP_OFFSET, BOARD_W, BOARD_H)

# ----------------------------
# HELPERS
# ----------------------------
def square_to_rowcol(n):
    """Convert square number (1..100) to (row, col) 0-based with zig-zag rows."""
    n = max(1, min(BOARD_SIZE*BOARD_SIZE, n))
    n -= 1
    row = n // BOARD_SIZE
    col_in_row = n % BOARD_SIZE
    if row % 2 == 0:
        col = col_in_row
    else:
        col = BOARD_SIZE - 1 - col_in_row
    return (BOARD_SIZE - 1 - row, col)  # invert rows (1 starts at bottom-left)

def square_to_center(n):
    r, c = square_to_rowcol(n)
    x = BOARD_RECT.left + c * CELL + CELL // 2
    y = BOARD_RECT.top + r * CELL + CELL // 2
    return x, y

def draw_board():
    # Background
    screen.fill((18, 18, 22))

    # Title bar
    pygame.draw.rect(screen, (30, 30, 36), (0, 0, WIDTH, TOP_OFFSET))
    title = BIG.render("Snakes & Ladders", True, (240, 240, 245))
    screen.blit(title, (MARGIN, 16))

    # Board grid
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            x = BOARD_RECT.left + c * CELL
            y = BOARD_RECT.top + r * CELL
            col = (50, 50, 58) if (r + c) % 2 == 0 else (60, 60, 70)
            pygame.draw.rect(screen, col, (x, y, CELL, CELL))

    # Numbers
    for n in range(1, BOARD_SIZE * BOARD_SIZE + 1):
        x, y = square_to_center(n)
        num = FONT.render(str(n), True, (220, 220, 230))
        screen.blit(num, (x - num.get_width() // 2, y - CELL // 2 + 4))

    # Draw ladders (green) and snakes (red)
    def draw_arrow(start_sq, end_sq, color):
        x1, y1 = square_to_center(start_sq)
        x2, y2 = square_to_center(end_sq)
        pygame.draw.line(screen, color, (x1, y1), (x2, y2), 6)
        # arrow head
        ang = atan2(y2 - y1, x2 - x1)
        ah = 12
        aw = 8
        p1 = (x2, y2)
        p2 = (x2 - ah * cos(ang) + aw * sin(ang), y2 - ah * sin(ang) - aw * cos(ang))
        p3 = (x2 - ah * cos(ang) - aw * sin(ang), y2 - ah * sin(ang) + aw * cos(ang))
        pygame.draw.polygon(screen, color, [p1, p2, p3])

    for s, e in LADDERS.items():
        draw_arrow(s, e, (52, 211, 153))
    for s, e in SNAKES.items():
        draw_arrow(s, e, (239, 68, 68))

    # Frame
    pygame.draw.rect(screen, (160, 160, 170), BOARD_RECT, 3)

def draw_players(positions, current_idx):
    # stack tokens in same cell by offset
    offsets = [
        (-10, -10), (10, -10), (-10, 10), (10, 10)
    ]
    for i, pos in enumerate(positions):
        x, y = square_to_center(max(1, pos) if pos > 0 else 1)
        ox, oy = offsets[i % len(offsets)]
        pygame.draw.circle(screen, (12, 12, 16), (x + ox, y + oy), 14)
        pygame.draw.circle(screen, PLAYER_COLORS[i], (x + ox, y + oy), 12)
        label = FONT.render(str(i + 1), True, (0, 0, 0))
        screen.blit(label, (x + ox - label.get_width() // 2, y + oy - label.get_height() // 2))
    # highlight current
    cx, cy = square_to_center(max(1, positions[current_idx]) if positions[current_idx] > 0 else 1)
    pygame.draw.circle(screen, (255, 255, 255), (cx, cy), 18, 2)

def draw_ui(current_idx, rolled_value, msg, winner):
    info = [
        f"Players: {NUM_PLAYERS}",
        f"Turn: Player {current_idx+1}",
        f"Last Roll: {rolled_value if rolled_value else '-'}",
        "Press SPACE or CLICK to roll",
        "Press R to restart, ESC to quit"
    ]
    if REQUIRE_EXACT_FINISH:
        info.append("Exact 100 required")
    else:
        info.append("Overshoot bounces back")

    x = BOARD_RECT.right + 24
    y = TOP_OFFSET
    for line in info:
        t = FONT.render(line, True, (235, 235, 240))
        screen.blit(t, (x, y))
        y += 24

    if msg:
        t = BIG.render(msg, True, (250, 250, 255))
        screen.blit(t, (MARGIN, HEIGHT - 48))

    if winner is not None:
        w = BIG.render(f"Player {winner+1} WINS! Press R to restart.", True, (255, 255, 255))
        screen.blit(w, (MARGIN, HEIGHT - 84))

# Dice drawing (nice vector pips)
def draw_die(surface, center, size, value, face_color=(245, 245, 250), edge=(40, 40, 48), pip=(32, 32, 36)):
    x, y = center
    rect = pygame.Rect(0, 0, size, size)
    rect.center = (x, y)
    pygame.draw.rect(surface, edge, rect.inflate(8, 8), border_radius=10)
    pygame.draw.rect(surface, face_color, rect, border_radius=10)
    # pip positions
    cx, cy = rect.center
    off = size * 0.22
    spots = {
        1: [(cx, cy)],
        2: [(cx - off, cy - off), (cx + off, cy + off)],
        3: [(cx - off, cy - off), (cx, cy), (cx + off, cy + off)],
        4: [(cx - off, cy - off), (cx + off, cy - off), (cx - off, cy + off), (cx + off, cy + off)],
        5: [(cx - off, cy - off), (cx + off, cy - off), (cx, cy),
            (cx - off, cy + off), (cx + off, cy + off)],
        6: [(cx - off, cy - off), (cx + off, cy - off), (cx - off, cy),
            (cx + off, cy), (cx - off, cy + off), (cx + off, cy + off)]
    }
    for px, py in spots[value]:
        pygame.draw.circle(surface, pip, (int(px), int(py)), int(size * 0.08))

# ----------------------------
# GAME LOGIC
# ----------------------------
def apply_snakes_ladders(pos):
    if pos in LADDERS:
        return LADDERS[pos], f"Ladder! {pos} → {LADDERS[pos]}"
    if pos in SNAKES:
        return SNAKES[pos], f"Snake! {pos} → {SNAKES[pos]}"
    return pos, ""

def next_position(current, roll):
    target = current + roll
    if REQUIRE_EXACT_FINISH:
        if target > 100:
            return current, "Need exact roll to finish."
    else:
        # bounce back
        if target > 100:
            over = target - 100
            target = 100 - over
    return target, ""

def main():
    global NUM_PLAYERS
    positions = [0 for _ in range(NUM_PLAYERS)]  # start "off board", display as 1
    turn = 0
    last_roll = None
    message = "Welcome! Press SPACE or CLICK to roll."
    winner = None

    # dice animation state
    animating = False
    anim_ticks = 0
    anim_face = 1
    final_roll = None

    # pre-place a UI area for die
    die_center = (BOARD_RECT.right + 82, TOP_OFFSET + 220)
    die_size = 96

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
                if event.key == pygame.K_r:
                    # restart
                    positions = [0 for _ in range(NUM_PLAYERS)]
                    turn = 0
                    last_roll = None
                    message = "Restarted! Press SPACE or CLICK to roll."
                    winner = None
                    animating = False
                    anim_ticks = 0
                if event.key == pygame.K_SPACE and winner is None and not animating:
                    animating = True
                    anim_ticks = 0
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if winner is None and not animating:
                    animating = True
                    anim_ticks = 0

        # Update dice animation
        if animating and winner is None:
            if anim_ticks % DICE_ANIM_SPEED == 0:
                anim_face = random.randint(1, 6)
            anim_ticks += 1
            if anim_ticks >= DICE_ANIM_FRAMES * DICE_ANIM_SPEED:
                animating = False
                final_roll = random.randint(1, 6)
                last_roll = final_roll

                # Move current player
                current = positions[turn] if positions[turn] > 0 else 1
                target, msg = next_position(current, final_roll)
                message = f"Player {turn+1} rolled {final_roll}. {msg}"
                if target != current:
                    positions[turn] = target
                    # apply snakes or ladders
                    new_pos, sl_msg = apply_snakes_ladders(target)
                    positions[turn] = new_pos
                    if sl_msg:
                        message = f"Player {turn+1} rolled {final_roll}. {sl_msg}"

                # Check win
                if positions[turn] == 100:
                    winner = turn
                    message = f"Player {turn+1} reaches 100! 🎉"

                # Next turn (extra roll on 6? Optional; not in classic rules)
                if winner is None:
                    turn = (turn + 1) % NUM_PLAYERS

        # Draw
        draw_board()
        draw_players(positions, turn if winner is None else winner)
        draw_ui(turn, last_roll, message, winner)
        # Draw dice (animated or last/final)
        if animating:
            draw_die(screen, die_center, die_size, anim_face)
        else:
            draw_die(screen, die_center, die_size, last_roll if last_roll else 1)

        pygame.display.flip()
        clock.tick(FPS)

if __name__ == "__main__":
    main()
