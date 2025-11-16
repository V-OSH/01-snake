"""
Enhanced Snake Fight Game with:
- Pause functionality
- Sound effects
- High score system
- Power-ups (Shield, Speed Boost, Score Multiplier)
- Better statistics tracking
- Settings menu
- Visual effects
"""

import pygame
import sys
import random
import heapq
import json
import os
from datetime import datetime

# Initialize pygame
pygame.init()
pygame.mixer.init()

# Screen dimensions
WIDTH = 1200
HEIGHT = 800
CELL_SIZE = 10

# Set up window
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake Fight - Enhanced Edition")

# Define colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
ORANGE = (255, 165, 0)
YELLOW = (255, 255, 0)
PURPLE = (128, 0, 128)
CYAN = (0, 255, 255)
GRAY = (128, 128, 128)
LIGHT_BLUE = (173, 216, 230)
GOLD = (255, 215, 0)
MAGENTA = (255, 0, 255)
DARK_GOLD = (218, 165, 32)

# Define directions
DIRECTIONS = {
    'RIGHT': (10, 0),
    'LEFT': (-10, 0),
    'UP': (0, -10),
    'DOWN': (0, 10)
}

# Game constants
SPRINT_SPEED = 25
NORMAL_SPEED = 10
NPC_SPEED_RATIO = 0.9
PLAYER_SPRINT_MULTIPLIER = 2

# Power-up types
POWERUP_TYPES = {
    'shield': {'color': CYAN, 'duration': 5000, 'spawn_chance': 0.35},
    'slow_motion': {'color': MAGENTA, 'duration': 8000, 'spawn_chance': 0.30},
    'multiplier': {'color': DARK_GOLD, 'duration': 10000, 'spawn_chance': 0.35}
}

# Sound system
sounds_enabled = True
sounds = {}

def load_sounds():
    """Load sound effects with error handling"""
    global sounds_enabled, sounds
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Try to load sounds, but don't crash if files don't exist
        sound_files = {
            'eat': 'eat.mp3',
            'death': 'death.mp3',
            'powerup': 'powerup.mp3',
            'boss_appear': 'boss.mp3'
        }
        
        for name, filename in sound_files.items():
            full_path = os.path.join(script_dir, filename)
            try:
                sounds[name] = pygame.mixer.Sound(full_path)
            except pygame.error as e:
                print(f"Warning: Could not load sound '{full_path}': {e}")
                sounds[name] = None
    except Exception as e:
        print(f"Error: Failed to initialize sound system: {e}")
        sounds_enabled = False

def play_sound(sound_name):
    """Play a sound if it exists and sounds are enabled"""
    if sounds_enabled and sound_name in sounds and sounds[sound_name]:
        sounds[sound_name].play()

# High score system
HIGH_SCORE_FILE = 'snake_highscores.json'

def load_high_scores():
    """Load high scores from file"""
    if os.path.exists(HIGH_SCORE_FILE):
        try:
            with open(HIGH_SCORE_FILE, 'r') as f:
                return json.load(f)
        except:
            return []
    return []

def save_high_score(score, stats):
    """Save a new high score"""
    high_scores = load_high_scores()
    high_scores.append({
        'score': score,
        'date': datetime.now().strftime("%Y-%m-%d %H:%M"),
        'stats': stats
    })
    high_scores.sort(key=lambda x: x['score'], reverse=True)
    high_scores = high_scores[:10]  # Keep top 10
    
    with open(HIGH_SCORE_FILE, 'w') as f:
        json.dump(high_scores, f, indent=2)

# Particle system for visual effects
class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.life = 30
        self.size = random.randint(2, 5)
    
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.vy += 0.2  # Gravity
    
    def draw(self, screen):
        if self.life > 0:
            alpha = int(255 * (self.life / 30))
            color = (*self.color[:3], alpha)
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)

particles = []

def create_particles(x, y, color, count=10):
    """Create particle effect"""
    for _ in range(count):
        particles.append(Particle(x, y, color))

def update_particles():
    """Update all particles"""
    global particles
    for particle in particles[:]:
        particle.update()
        if particle.life <= 0:
            particles.remove(particle)

def draw_particles(screen):
    """Draw all particles"""
    for particle in particles:
        particle.draw(screen)

# A* pathfinding algorithm
def a_star_search(start, goal, obstacles):
    open_set = []
    heapq.heappush(open_set, (0, start))
    came_from = {}
    g_score = {start: 0}
    f_score = {start: heuristic(start, goal)}

    while open_set:
        _, current = heapq.heappop(open_set)

        if current == goal:
            return reconstruct_path(came_from, current)

        for neighbor in get_neighbors(current, obstacles):
            tentative_g_score = g_score[current] + 1

            if neighbor not in g_score or tentative_g_score < g_score[neighbor]:
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g_score
                f_score[neighbor] = tentative_g_score + heuristic(neighbor, goal)
                if neighbor not in [i[1] for i in open_set]:
                    heapq.heappush(open_set, (f_score[neighbor], neighbor))

    return None

def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

def get_neighbors(pos, obstacles):
    neighbors = []
    for direction in DIRECTIONS.values():
        new_pos = (pos[0] + direction[0], pos[1] + direction[1])
        if 0 <= new_pos[0] < WIDTH and 0 <= new_pos[1] < HEIGHT and new_pos not in obstacles:
            neighbors.append(new_pos)
    return neighbors

def reconstruct_path(came_from, current):
    total_path = [current]
    while current in came_from:
        current = came_from[current]
        total_path.append(current)
    return total_path[::-1]

def reset_game():
    """Reset all game variables"""
    global snake_pos, snake_body, direction, change_to, food_pos, food_spawn
    global npc_snakes, score, food_count, sprint_start_time, last_penalty_count
    global npc_move_accumulator, barriers, boss_snake_countdown, boss_snake
    global is_boss_spawned, boss_health, game_start_time, enemies_defeated
    global max_length, active_powerups, powerup_pos, powerup_type, powerup_spawn
    global particles, shield_active, slow_motion_active, multiplier_active
    global final_time_survived, score_saved
    
    snake_pos = [100, 50]
    snake_body = [[100, 50], [90, 50], [80, 50]]
    direction = 'RIGHT'
    change_to = direction
    food_pos = [random.randrange(1, WIDTH // CELL_SIZE) * CELL_SIZE, 
                random.randrange(1, HEIGHT // CELL_SIZE) * CELL_SIZE]
    food_spawn = True
    npc_snakes = []
    barriers = []
    score = 0
    food_count = 0
    sprint_start_time = 0
    last_penalty_count = 0
    npc_move_accumulator = 0.0
    boss_snake_countdown = 20
    boss_snake = {}
    is_boss_spawned = False
    boss_health = 0
    game_start_time = pygame.time.get_ticks()
    enemies_defeated = 0
    max_length = 3
    particles = []
    
    # Power-up system
    active_powerups = []
    powerup_pos = None
    powerup_type = None
    powerup_spawn = False
    shield_active = False
    slow_motion_active = False
    speed_boost_active = False
    multiplier_active = False

def generate_barrier():
    """Generate barriers in front of player"""
    global barriers, snake_pos, direction, snake_body, npc_snakes

    for _ in range(20):
        barrier_len = random.randint(10, 25)
        thickness = 2

        is_vertical = direction in ['LEFT', 'RIGHT']
        distance = random.randint(20, 40) * CELL_SIZE

        if direction == 'RIGHT':
            base_x = snake_pos[0] + distance
            base_y = random.randrange(CELL_SIZE, HEIGHT - (barrier_len * CELL_SIZE))
        elif direction == 'LEFT':
            base_x = snake_pos[0] - distance
            base_y = random.randrange(CELL_SIZE, HEIGHT - (barrier_len * CELL_SIZE))
        elif direction == 'DOWN':
            base_y = snake_pos[1] + distance
            base_x = random.randrange(CELL_SIZE, WIDTH - (barrier_len * CELL_SIZE))
        else:
            base_y = snake_pos[1] - distance
            base_x = random.randrange(CELL_SIZE, WIDTH - (barrier_len * CELL_SIZE))

        base_x = (base_x // CELL_SIZE) * CELL_SIZE
        base_y = (base_y // CELL_SIZE) * CELL_SIZE

        new_barrier = []
        is_valid = True
        
        for i in range(barrier_len):
            if is_vertical:
                pos1 = (base_x, base_y + i * CELL_SIZE)
                pos2 = (base_x + CELL_SIZE, base_y + i * CELL_SIZE)
                new_barrier.extend([list(pos1), list(pos2)])
            else:
                pos1 = (base_x + i * CELL_SIZE, base_y)
                pos2 = (base_x + i * CELL_SIZE, base_y + CELL_SIZE)
                new_barrier.extend([list(pos1), list(pos2)])

        all_obstacles = [tuple(p) for p in snake_body] + \
                       [tuple(p) for npc in npc_snakes for p in npc['body']] + \
                       [tuple(p) for p in barriers]
        
        for pos in new_barrier:
            if not (CELL_SIZE <= pos[0] < WIDTH - CELL_SIZE and 
                   CELL_SIZE <= pos[1] < HEIGHT - CELL_SIZE):
                is_valid = False
                break
            if tuple(pos) in all_obstacles:
                is_valid = False
                break
        
        if is_valid:
            barriers.extend(new_barrier)
            return

def get_full_boss_body():
    """Get all cells occupied by boss"""
    if not is_boss_spawned:
        return set()

    full_body = set()
    center_line = boss_snake['body']
    
    for i in range(1, len(center_line)): 
        x, y = center_line[i]
        
        is_vertical = False
        if i < len(center_line) - 1:
            next_x, next_y = center_line[i+1]
            if x == next_x:
                is_vertical = True
        
        full_body.add(tuple(center_line[i]))
        if is_vertical:
            full_body.add((x - CELL_SIZE, y))
            full_body.add((x + CELL_SIZE, y))
        else:
            full_body.add((x, y - CELL_SIZE))
            full_body.add((x, y + CELL_SIZE))
    return full_body

def spawn_boss():
    """Spawn boss snake"""
    global is_boss_spawned, boss_health, boss_snake, snake_pos

    is_boss_spawned = True
    boss_health = 20
    play_sound('boss_appear')

    margin = 5 * CELL_SIZE
    corners = [
        (margin, margin),
        (WIDTH - margin, margin),
        (margin, HEIGHT - margin),
        (WIDTH - margin, HEIGHT - margin)
    ]

    farthest_corner = None
    max_dist = -1
    player_pos = tuple(snake_pos)

    for corner in corners:
        dist = abs(corner[0] - player_pos[0]) + abs(corner[1] - player_pos[1])
        if dist > max_dist:
            max_dist = dist
            farthest_corner = corner

    spawn_x, spawn_y = farthest_corner

    possible_body_directions = []
    if spawn_x < WIDTH / 2:
        possible_body_directions.append('LEFT')
    else:
        possible_body_directions.append('RIGHT')
    
    if spawn_y < HEIGHT / 2:
        possible_body_directions.append('UP')
    else:
        possible_body_directions.append('DOWN')
    
    body_direction = random.choice(possible_body_directions)

    if body_direction == 'LEFT':
        movement_direction = 'RIGHT'
    elif body_direction == 'RIGHT':
        movement_direction = 'LEFT'
    elif body_direction == 'UP':
        movement_direction = 'DOWN'
    else:
        movement_direction = 'UP'

    body = []
    for i in range(50):
        x = spawn_x + i * DIRECTIONS[body_direction][0]
        y = spawn_y + i * DIRECTIONS[body_direction][1]
        body.append([x, y])

    boss_snake = {
        'body': body,
        'direction': movement_direction,
        'move_counter': 0,
        'move_accumulator': 0.0
    }

def update_boss():
    """Update boss snake AI and movement"""
    global boss_snake, barriers, food_pos, food_spawn, snake_pos, direction
    global snake_body, npc_snakes
    
    boss_speed_ratio = 1.3
    boss_snake['move_accumulator'] += boss_speed_ratio

    if boss_snake['move_accumulator'] < 1.0:
        return

    boss_snake['move_accumulator'] -= 1.0

    boss_head_pos = tuple(boss_snake['body'][0])

    player_dir = direction
    player_head = snake_pos
    goal_offset = 5 * CELL_SIZE

    if player_dir == 'RIGHT':
        goal_pos = (player_head[0] - goal_offset, player_head[1])
    elif player_dir == 'LEFT':
        goal_pos = (player_head[0] + goal_offset, player_head[1])
    elif player_dir == 'UP':
        goal_pos = (player_head[0], player_head[1] + goal_offset)
    else:
        goal_pos = (player_head[0], player_head[1] - goal_offset)

    goal_pos = (
        max(0, min(WIDTH - CELL_SIZE, goal_pos[0])),
        max(0, min(HEIGHT - CELL_SIZE, goal_pos[1]))
    )
    goal_pos = (
        (goal_pos[0] // CELL_SIZE) * CELL_SIZE,
        (goal_pos[1] // CELL_SIZE) * CELL_SIZE
    )

    all_obstacles = set(tuple(p) for p in snake_body)
    all_obstacles.update(tuple(p) for p in barriers)
    for npc in npc_snakes:
        all_obstacles.update(tuple(p) for p in npc['body'])
    all_obstacles.update(tuple(p) for p in boss_snake['body'][1:])

    if goal_pos in all_obstacles:
        all_obstacles.remove(goal_pos)

    path = a_star_search(boss_head_pos, goal_pos, all_obstacles)

    if path and len(path) > 1:
        new_head = list(path[1])
        boss_snake['body'].insert(0, new_head)
        boss_snake['body'].pop()

    full_boss_body_set = get_full_boss_body()
    
    barriers[:] = [b for b in barriers if tuple(b) not in full_boss_body_set]

    if tuple(food_pos) in full_boss_body_set:
        food_spawn = False

def update_powerups():
    """Update active power-ups"""
    global active_powerups, shield_active, slow_motion_active, multiplier_active
    
    current_time = pygame.time.get_ticks()
    active_powerups = [p for p in active_powerups if current_time < p['end_time']]
    
    shield_active = any(p['type'] == 'shield' for p in active_powerups)
    slow_motion_active = any(p['type'] == 'slow_motion' for p in active_powerups)
    multiplier_active = any(p['type'] == 'multiplier' for p in active_powerups)

def spawn_powerup():
    """Spawn a random power-up"""
    global powerup_pos, powerup_type, powerup_spawn
    
    # Choose random power-up type
    rand = random.random()
    cumulative = 0
    for ptype, pdata in POWERUP_TYPES.items():
        cumulative += pdata['spawn_chance']
        if rand <= cumulative:
            powerup_type = ptype
            break
    
    # Find valid position
    while True:
        powerup_pos = [random.randrange(1, WIDTH // CELL_SIZE) * CELL_SIZE,
                      random.randrange(1, HEIGHT // CELL_SIZE) * CELL_SIZE]
        
        is_valid = True
        for barrier_segment in barriers:
            if powerup_pos == barrier_segment:
                is_valid = False
                break
        
        if is_valid and powerup_pos != food_pos:
            break
    
    powerup_spawn = True

def draw_text_centered(text, font, color, y):
    """Draw centered text"""
    text_surface = font.render(text, True, color)
    text_rect = text_surface.get_rect(center=(WIDTH // 2, y))
    screen.blit(text_surface, text_rect)

def draw_button(text, rect, color, text_color=BLACK):
    """Draw a button and return if it's hovered"""
    mouse_pos = pygame.mouse.get_pos()
    hovered = rect.collidepoint(mouse_pos)
    
    button_color = tuple(min(c + 30, 255) for c in color) if hovered else color
    pygame.draw.rect(screen, button_color, rect)
    pygame.draw.rect(screen, WHITE, rect, 2)
    
    font = pygame.font.SysFont('Arial', 40)
    text_surface = font.render(text, True, text_color)
    text_rect = text_surface.get_rect(center=rect.center)
    screen.blit(text_surface, text_rect)
    
    return hovered

# Load sounds
load_sounds()

# Game state variables
game_state = 'main_menu'
settings_volume = 50

# Initialize game variables
reset_game()

# Main game loop
running = True
clock = pygame.time.Clock()

while running:
    # Define a base speed for the game clock for this frame
    base_game_speed = NORMAL_SPEED
    # Main Menu
    if game_state == 'main_menu':
        screen.fill(BLACK)
        
        # Title
        title_font = pygame.font.SysFont('Arial', 72, bold=True)
        title_text = title_font.render('SNAKE FIGHT', True, GREEN)
        title_rect = title_text.get_rect(center=(WIDTH // 2, 100))
        screen.blit(title_text, title_rect)
        
        subtitle_font = pygame.font.SysFont('Arial', 24)
        subtitle_text = subtitle_font.render('Enhanced Edition', True, WHITE)
        subtitle_rect = subtitle_text.get_rect(center=(WIDTH // 2, 150))
        screen.blit(subtitle_text, subtitle_rect)
        
        # Buttons
        start_button = pygame.Rect(WIDTH // 2 - 100, 250, 200, 60)
        settings_button = pygame.Rect(WIDTH // 2 - 100, 330, 200, 60)
        quit_button = pygame.Rect(WIDTH // 2 - 100, 410, 200, 60)
        
        draw_button('Start', start_button, GREEN)
        draw_button('Settings', settings_button, BLUE)
        draw_button('Quit', quit_button, RED)
        
        # High Scores
        high_scores = load_high_scores()
        if high_scores:
            hs_font = pygame.font.SysFont('Arial', 28, bold=True)
            hs_title = hs_font.render('High Scores', True, GOLD)
            screen.blit(hs_title, (WIDTH // 2 - 80, 500))
            
            score_font = pygame.font.SysFont('Arial', 20)
            for i, entry in enumerate(high_scores[:5]):
                score_text = score_font.render(f"{i+1}. {entry['score']} pts - {entry['date']}", 
                                              True, WHITE)
                screen.blit(score_text, (WIDTH // 2 - 150, 540 + i * 25))
        
        # Controls
        controls_font = pygame.font.SysFont('Arial', 18)
        controls = [
            "Arrow Keys - Move | Shift - Sprint | ESC - Pause",
            "Eat food to grow. Avoid enemies and barriers.",
            "Power-ups: Shield (Cyan), Slow Motion (Magenta), 2x Score (Gold)"
        ]
        for i, line in enumerate(controls):
            text = controls_font.render(line, True, GRAY)
            text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT - 80 + i * 25))
            screen.blit(text, text_rect)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if start_button.collidepoint(event.pos):
                    reset_game()
                    game_state = 'playing'
                elif settings_button.collidepoint(event.pos):
                    game_state = 'settings'
                elif quit_button.collidepoint(event.pos):
                    running = False
    
    # Settings Menu
    elif game_state == 'settings':
        screen.fill(BLACK)
        
        draw_text_centered('SETTINGS', pygame.font.SysFont('Arial', 60, bold=True), WHITE, 100)
        
        # Volume control
        volume_font = pygame.font.SysFont('Arial', 30)
        volume_text = volume_font.render(f'Volume: {settings_volume}%', True, WHITE)
        screen.blit(volume_text, (WIDTH // 2 - 100, 250))
        
        minus_button = pygame.Rect(WIDTH // 2 - 150, 300, 50, 50)
        plus_button = pygame.Rect(WIDTH // 2 + 100, 300, 50, 50)
        back_button = pygame.Rect(WIDTH // 2 - 100, 400, 200, 60)
        
        draw_button('-', minus_button, RED)
        draw_button('+', plus_button, GREEN)
        draw_button('Back', back_button, BLUE)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN:
                if minus_button.collidepoint(event.pos):
                    settings_volume = max(0, settings_volume - 10)
                    pygame.mixer.music.set_volume(settings_volume / 100)
                elif plus_button.collidepoint(event.pos):
                    settings_volume = min(100, settings_volume + 10)
                    pygame.mixer.music.set_volume(settings_volume / 100)
                elif back_button.collidepoint(event.pos):
                    game_state = 'main_menu'
    
    # Pause Screen
    elif game_state == 'paused':
        # Draw game state in background (dimmed)
        overlay = pygame.Surface((WIDTH, HEIGHT))
        overlay.set_alpha(180)
        overlay.fill(BLACK)
        screen.blit(overlay, (0, 0))
        
        draw_text_centered('PAUSED', pygame.font.SysFont('Arial', 80, bold=True), WHITE, HEIGHT // 2 - 50)
        draw_text_centered('Press ESC to Resume', pygame.font.SysFont('Arial', 30), GRAY, HEIGHT // 2 + 20)
        
        resume_button = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 80, 200, 60)
        menu_button = pygame.Rect(WIDTH // 2 - 100, HEIGHT // 2 + 160, 200, 60)
        
        draw_button('Resume', resume_button, GREEN)
        draw_button('Main Menu', menu_button, RED)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    game_state = 'playing'
            if event.type == pygame.MOUSEBUTTONDOWN:
                if resume_button.collidepoint(event.pos):
                    game_state = 'playing'
                elif menu_button.collidepoint(event.pos):
                    game_state = 'main_menu'
    
    # Game Over Screen
    elif game_state == 'game_over':
        screen.fill(BLACK)
        
        draw_text_centered('GAME OVER', pygame.font.SysFont('Arial', 72, bold=True), RED, 80)
        
        # Only calculate and save stats once
        if not score_saved:
            stats = {
                'time': final_time_survived,
                'food': food_count,
                'enemies': enemies_defeated,
                'max_length': max_length
            }
            save_high_score(score, stats)
            score_saved = True
        
        # Display stats using the stored values
        stats_font = pygame.font.SysFont('Arial', 32)
        stats_list = [
            f'Final Score: {score}',
            f'Time Survived: {final_time_survived}s',
            f'Food Eaten: {food_count}',
            f'Enemies Defeated: {enemies_defeated}',
            f'Max Length: {max_length}'
        ]
        
        for i, stat in enumerate(stats_list):
            color = GOLD if i == 0 else WHITE
            draw_text_centered(stat, stats_font, color, 200 + i * 50)
        
        retry_button = pygame.Rect(WIDTH // 2 - 150, HEIGHT - 180, 130, 60)
        menu_button = pygame.Rect(WIDTH // 2 + 20, HEIGHT - 180, 130, 60)
        
        draw_button('Retry', retry_button, GREEN)
        draw_button('Menu', menu_button, BLUE)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    reset_game()
                    game_state = 'playing'
            if event.type == pygame.MOUSEBUTTONDOWN:
                if retry_button.collidepoint(event.pos):
                    reset_game()
                    game_state = 'playing'
                elif menu_button.collidepoint(event.pos):
                    game_state = 'main_menu'
    
    # Playing State
    elif game_state == 'playing':
        # Boss spawning
        if boss_snake_countdown <= 0 and not is_boss_spawned:
            spawn_boss()

        if is_boss_spawned:
            update_boss()

        # Event handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    change_to = 'RIGHT'
                if event.key == pygame.K_LEFT:
                    change_to = 'LEFT'
                if event.key == pygame.K_UP:
                    change_to = 'UP'
                if event.key == pygame.K_DOWN:
                    change_to = 'DOWN'
                if event.key == pygame.K_ESCAPE:
                    game_state = 'paused'

        # Sprint logic
        keys = pygame.key.get_pressed()
        is_sprinting = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]

        # Determine base game speed (for clock.tick)
        if slow_motion_active:
            base_game_speed = int(NORMAL_SPEED * 0.6)

        player_move_multiplier = 1
        if is_sprinting:
            player_move_multiplier = PLAYER_SPRINT_MULTIPLIER
            if sprint_start_time == 0:
                sprint_start_time = pygame.time.get_ticks()
                last_penalty_count = 0

            elapsed_ms = pygame.time.get_ticks() - sprint_start_time
            penalties_to_apply = (elapsed_ms // 10000) - last_penalty_count

            if penalties_to_apply > 0:
                for _ in range(penalties_to_apply):
                    if len(snake_body) > 1:
                        snake_body.pop()
                last_penalty_count += penalties_to_apply
        else:
            sprint_start_time = 0

        # Update direction
        if change_to == 'RIGHT' and not direction == 'LEFT':
            direction = 'RIGHT'
        if change_to == 'LEFT' and not direction == 'RIGHT':
            direction = 'LEFT'
        if change_to == 'UP' and not direction == 'DOWN':
            direction = 'UP'
        if change_to == 'DOWN' and not direction == 'UP':
            direction = 'DOWN'

        # Move snake
        snake_pos[0] += DIRECTIONS[direction][0] * player_move_multiplier
        snake_pos[1] += DIRECTIONS[direction][1] * player_move_multiplier

        # Add new head
        snake_body.insert(0, list(snake_pos))

        # Check food collision
        if snake_pos == food_pos:
            points = 2 if multiplier_active else 1
            score += points
            food_count += 1
            food_spawn = False
            play_sound('eat')
            create_particles(food_pos[0], food_pos[1], RED, 15)

            if is_boss_spawned:
                boss_health -= 1
                if boss_health <= 0:
                    is_boss_spawned = False
                    boss_snake = {}
                    enemies_defeated += 1
                    create_particles(boss_snake['body'][0][0] if boss_snake else WIDTH//2, 
                                   boss_snake['body'][0][1] if boss_snake else HEIGHT//2, 
                                   ORANGE, 30)
            elif boss_snake_countdown > 0:
                boss_snake_countdown -= 1

            # Track max length
            if len(snake_body) > max_length:
                max_length = len(snake_body)

            # Spawn barrier every 5 points
            if score > 0 and score % 5 == 0:
                generate_barrier()

            # Remove expired NPCs
            for npc in npc_snakes[:]:
                if score - npc['spawn_score'] >= 3:
                    npc_snakes.remove(npc)
                    enemies_defeated += 1

            # Spawn new NPC every 5 food
            if food_count > 0 and food_count % 5 == 0:
                while True:
                    npc_snake_pos = [random.randrange(1, WIDTH // CELL_SIZE) * CELL_SIZE,
                                    random.randrange(1, HEIGHT // CELL_SIZE) * CELL_SIZE]
                    if tuple(npc_snake_pos) != tuple(food_pos):
                        break
                
                npc_snake_body = [[npc_snake_pos[0], npc_snake_pos[1]]]
                for i in range(1, 10):
                    npc_snake_body.append([npc_snake_pos[0] - i * 10, npc_snake_pos[1]])
                
                new_npc = {'body': npc_snake_body, 'spawn_score': score}
                npc_snakes.append(new_npc)
            
            # Spawn power-up randomly (20% chance)
            if random.random() < 0.2 and not powerup_spawn:
                spawn_powerup()
        else:
            snake_body.pop()

        # Check power-up collision
        if powerup_spawn and snake_pos == powerup_pos:
            play_sound('powerup')
            create_particles(powerup_pos[0], powerup_pos[1], 
                           POWERUP_TYPES[powerup_type]['color'], 20)
            
            active_powerups.append({
                'type': powerup_type,
                'end_time': pygame.time.get_ticks() + POWERUP_TYPES[powerup_type]['duration']
            })
            
            powerup_spawn = False
            powerup_pos = None

        # Update power-ups
        update_powerups()

        # Update NPC snakes
        npc_move_accumulator += NPC_SPEED_RATIO
        if npc_move_accumulator >= 1.0:
            npc_move_accumulator -= 1.0
            for npc in npc_snakes[:]:
                npc_snake_body = npc['body']
                npc_snake_pos = npc_snake_body[0]

                # Check NPC collision with barriers/boss
                if list(npc_snake_pos) in barriers:
                    npc_snakes.remove(npc)
                    continue
                if is_boss_spawned and tuple(npc_snake_pos) in get_full_boss_body():
                    npc_snakes.remove(npc)
                    continue

                # AI target selection
                target_choice = random.choice(['player', 'food'])
                goal_pos = tuple(snake_pos) if target_choice == 'player' else tuple(food_pos)

                obstacles = set(tuple(pos) for pos in snake_body + barriers + 
                              [p for other_npc in npc_snakes if other_npc != npc 
                               for p in other_npc['body']] + npc['body'][1:])
                if is_boss_spawned:
                    obstacles.update(get_full_boss_body())
                
                temp_obstacles = obstacles.copy()
                if goal_pos in temp_obstacles:
                    temp_obstacles.remove(goal_pos)

                path = a_star_search(tuple(npc_snake_pos), goal_pos, temp_obstacles)
                
                if path and len(path) > 1:
                    next_pos = path[1]
                    npc_snake_body.insert(0, list(next_pos))
                    
                    if tuple(next_pos) != tuple(food_pos):
                        npc_snake_body.pop()
                    else:
                        food_spawn = False

        # Spawn new food
        if not food_spawn:
            while True:
                food_pos = [random.randrange(1, WIDTH // CELL_SIZE) * CELL_SIZE,
                           random.randrange(1, HEIGHT // CELL_SIZE) * CELL_SIZE]
                
                is_valid = True
                for barrier_segment in barriers:
                    if food_pos == barrier_segment:
                        is_valid = False
                        break
                
                if is_valid:
                    break
            food_spawn = True

        # Update particles
        update_particles()

        # Draw everything
        screen.fill(BLACK)
        
        # Draw barriers
        for pos in barriers:
            pygame.draw.rect(screen, WHITE, pygame.Rect(pos[0], pos[1], 10, 10))

        # Draw boss
        if is_boss_spawned:
            for pos in get_full_boss_body():
                pygame.draw.rect(screen, ORANGE, pygame.Rect(pos[0], pos[1], CELL_SIZE, CELL_SIZE))
            
            boss_head_pos = boss_snake['body'][0]
            head_rect_size = 3 * CELL_SIZE
            head_draw_x = boss_head_pos[0] - CELL_SIZE
            head_draw_y = boss_head_pos[1] - CELL_SIZE
            pygame.draw.rect(screen, RED, pygame.Rect(head_draw_x, head_draw_y, 
                                                      head_rect_size, head_rect_size))

        # Draw player snake
        if snake_body:
            # Head color changes with shield
            head_color = CYAN if shield_active else WHITE
            pygame.draw.rect(screen, head_color, 
                           pygame.Rect(snake_body[0][0], snake_body[0][1], 10, 10))
            
            # Body color changes with slow motion
            body_color = MAGENTA if slow_motion_active else GREEN
            for pos in snake_body[1:]:
                pygame.draw.rect(screen, body_color, 
                               pygame.Rect(pos[0], pos[1], 10, 10))
        
        # Draw NPC snakes
        for npc in npc_snakes:
            if npc['body']:
                pygame.draw.rect(screen, WHITE, 
                               pygame.Rect(npc['body'][0][0], npc['body'][0][1], 10, 10))
                for pos in npc['body'][1:]:
                    pygame.draw.rect(screen, BLUE, 
                                   pygame.Rect(pos[0], pos[1], 10, 10))
        
        # Draw food
        pygame.draw.rect(screen, RED, pygame.Rect(food_pos[0], food_pos[1], 10, 10))
        
        # Draw power-up
        if powerup_spawn and powerup_pos:
            color = POWERUP_TYPES[powerup_type]['color']
            pygame.draw.circle(screen, color, 
                             (powerup_pos[0] + 5, powerup_pos[1] + 5), 7)
            # Pulsing effect
            pulse = abs((pygame.time.get_ticks() % 1000) - 500) / 100
            pygame.draw.circle(screen, color, 
                             (powerup_pos[0] + 5, powerup_pos[1] + 5), 
                             int(7 + pulse), 1)

        # Draw particles
        draw_particles(screen)

        # Check collisions
        collision_detected = False
        if not shield_active:
            # Wall collision (teleport)
            if snake_pos[0] > WIDTH - CELL_SIZE:
                snake_pos[0] = random.randrange(1, WIDTH // CELL_SIZE) * CELL_SIZE
                snake_pos[1] = 0
            elif snake_pos[0] < 0:
                snake_pos[0] = random.randrange(1, WIDTH // CELL_SIZE) * CELL_SIZE
                snake_pos[1] = HEIGHT - CELL_SIZE
            elif snake_pos[1] < 0:
                snake_pos[0] = 0
                snake_pos[1] = random.randrange(1, HEIGHT // CELL_SIZE) * CELL_SIZE
            elif snake_pos[1] > HEIGHT - CELL_SIZE:
                snake_pos[0] = WIDTH - CELL_SIZE
                snake_pos[1] = random.randrange(1, HEIGHT // CELL_SIZE) * CELL_SIZE
            
            # Self collision
            for block in snake_body[1:]:
                if snake_pos == block:
                    collision_detected = True
                    break
            
            # Barrier collision
            if not collision_detected:
                for block in barriers:
                    if snake_pos == block:
                        collision_detected = True
                        break

            # NPC collision
            if not collision_detected:
                for npc in npc_snakes:
                    for block in npc['body']:
                        if snake_pos == block:
                            collision_detected = True
                            break
                    if collision_detected:
                        break
            
            # Boss collision
            if not collision_detected and is_boss_spawned:
                if tuple(snake_pos) in get_full_boss_body():
                    collision_detected = True
            
            # Handle game over
            if collision_detected:
                play_sound('death')
                final_time_survived = (pygame.time.get_ticks() - game_start_time) // 1000
                score_saved = False
                game_state = 'game_over'

        # Draw UI
        font = pygame.font.SysFont('Arial', 20)
        
        # Score with multiplier indicator
        score_color = GOLD if multiplier_active else WHITE
        score_text = font.render(f'Score: {score}', True, score_color)
        screen.blit(score_text, (10, 10))

        # Counters
        npc_counter = 5 - (food_count % 5)
        npc_text = font.render(f'Next Enemy: {npc_counter}', True, WHITE)
        screen.blit(npc_text, (10, 35))

        barrier_counter = 5 - (score % 5)
        barrier_text = font.render(f'Next Barrier: {barrier_counter}', True, WHITE)
        screen.blit(barrier_text, (10, 60))

        boss_text = font.render(f'Boss in: {boss_snake_countdown}', True, WHITE)
        screen.blit(boss_text, (10, 85))

        # Enemy health
        if len(npc_snakes) > 0:
            oldest_npc = npc_snakes[0]
            npc_health = max(0, 3 - (score - oldest_npc['spawn_score']))
            health_text = font.render(f'Enemy Health: {npc_health}/3', True, WHITE)
            screen.blit(health_text, (10, 110))

        # Boss health
        if is_boss_spawned:
            boss_health_text = font.render(f'Boss Health: {boss_health}', True, ORANGE)
            screen.blit(boss_health_text, (10, 135))

        # Active power-ups display
        powerup_y = 160
        for powerup in active_powerups:
            time_left = (powerup['end_time'] - pygame.time.get_ticks()) / 1000
            ptype = powerup['type']
            color = POWERUP_TYPES[ptype]['color']
            
            if ptype == 'shield':
                text = f'Shield: {time_left:.1f}s'
            elif ptype == 'slow_motion':
                text = f'Slow Motion: {time_left:.1f}s'
            else:
                text = f'2x Score: {time_left:.1f}s'
            
            powerup_text = font.render(text, True, color)
            screen.blit(powerup_text, (10, powerup_y))
            powerup_y += 25

        # Snake length
        length_text = font.render(f'Length: {len(snake_body)}', True, WHITE)
        screen.blit(length_text, (WIDTH - 120, 10))

        # Controls hint
        hint_font = pygame.font.SysFont('Arial', 16)
        hint_text = hint_font.render('ESC: Pause', True, GRAY)
        screen.blit(hint_text, (WIDTH - 100, HEIGHT - 25))

    pygame.display.update()
    clock.tick(base_game_speed if game_state == 'playing' else 30)

# Cleanup
pygame.quit()
sys.exit()
