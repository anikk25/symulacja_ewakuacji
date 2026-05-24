import pygame, random

pygame.init()

size = width, height = 600, 600
SCREEN = pygame.display.set_mode(size)
pygame.display.set_caption("Evacuation Simulation")

clock = pygame.time.Clock()
FPS = 30

tile_size = 20
start_ticks = 0
seconds_since_start = 0
final_time = None

# Agent movement speed control (milliseconds)
last_move_time = 0         
move_delay = 200

num_agents = 50
agents_list = []
active_agents = 0

simulation_started = False
building_data = []

wall_group = pygame.sprite.Group()
door_group = pygame.sprite.Group()
exit_group = pygame.sprite.Group()
potential_exit_group = pygame.sprite.Group()
walls = []
doors = []
exits = []

button = pygame.Rect(225, 170, 150, 50)
restart_button = pygame.Rect(225, 300, 150, 50)
btn_minus = pygame.Rect(170, 110, 30, 30)
btn_plus = pygame.Rect(400, 110, 30, 30)

GREY = 60, 60, 60
BACKGROUND = 50, 50, 50
YELLOW = 255, 255, 0
BLUE = 70, 230, 255
RED = 255, 0, 0
GREEN = 0, 255, 0
WHITE = 255, 255, 255
DARK_RED = 100, 0, 0
DARK_GREY = 30, 30, 30

FONT = pygame.font.SysFont('Futura', 25)

ROOM_DOORS = {
    "2": [15, 20],
    "3": [25, 14]
}

def draw_grid(tile_size):
    SCREEN.fill(BACKGROUND)
    for x in range(tile_size, width, tile_size):
        pygame.draw.line(SCREEN, GREY, (x, 0), (x, height))
    for y in range(tile_size, height, tile_size):
        pygame.draw.line(SCREEN, GREY, (0, y), (width, y))

def get_next_move_bfs(start, target, walls_list):
    # Convert lists to tuples and sets for O(1) lookup performance
    start_tuple = tuple(start)
    target_tuple = tuple(target)
    walls_set = set(tuple(w) for w in walls_list)

    queue = [start_tuple]
    came_from = {start_tuple: None}

    while queue:
        current = queue.pop(0)
        
        if current == target_tuple:
            break
            
        for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
            next_node = (current[0] + dx, current[1] + dy)
            if next_node not in walls_set and next_node not in came_from:
                queue.append(next_node)
                came_from[next_node] = current

    # Return None if target is entirely blocked
    if target_tuple not in came_from:
        return None

    # Backtrack from target to find the immediate next step
    curr = target_tuple
    path = []
    while curr != start_tuple:
        path.append(curr)
        curr = came_from[curr]

    if path:
        return list(path[-1])
    return None

def get_bfs_distance(start, target, walls_list):
    start_tuple = tuple(start)
    target_tuple = tuple(target)
    walls_set = set(tuple(w) for w in walls_list)

    queue = [(start_tuple, 0)] 
    visited = {start_tuple}

    while queue:
        current, dist = queue.pop(0)
        
        if current == target_tuple:
            return dist
            
        for dx, dy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
            next_node = (current[0] + dx, current[1] + dy)
            if next_node not in walls_set and next_node not in visited:
                visited.add(next_node)
                queue.append((next_node, dist + 1))
    
    return float('inf') 

def agents_position():
    pos = [random.randint(1,28), random.randint(1,28)]
    while pos in walls or pos in doors or pos in exits:
        pos = [random.randint(1,28), random.randint(1,28)]
    return pos

def display_text(txt, color, font, x, y, center_x=False):
    text = font.render(txt, True, color)
    if center_x:
        text_rect = text.get_rect()
        text_rect.midtop = (width // 2, y) 
        SCREEN.blit(text, text_rect)
    else:
        SCREEN.blit(text, (x,y))

def start_evacuation_screen():
    draw_grid(tile_size)
    wall_group.draw(SCREEN)
    door_group.draw(SCREEN)
    exit_group.draw(SCREEN)
    potential_exit_group.draw(SCREEN)

    overlay = pygame.Surface((width, 220))
    overlay.set_alpha(180)
    overlay.fill(DARK_GREY)
    SCREEN.blit(overlay, (0, 20))

    display_text(f"Symulacja ewakuacji z recepcji hotelowej", RED, FONT, 0, 35, center_x=True)
    display_text("Kliknij w ciemnoczerwone pola, aby dodac wyjscia", WHITE, FONT, 0, 70, center_x=True)

    display_text(f"Liczba agentow: {num_agents}", WHITE, FONT, 0, 115, center_x=True)
    
    pygame.draw.rect(SCREEN, RED, btn_minus)
    display_text("-", WHITE, FONT, btn_minus.x + 10, btn_minus.y + 5)
    
    pygame.draw.rect(SCREEN, GREEN, btn_plus)
    display_text("+", BACKGROUND, FONT, btn_plus.x + 8, btn_plus.y + 5)

    pygame.draw.rect(SCREEN, GREEN, button)
    display_text("START", BACKGROUND, FONT, 0, button.y + 13, center_x=True)

def end_evacuation_screen(time_in_seconds):
    SCREEN.fill(GREY)
    tekst = f"Ewakuacja zakończona! Całkowity czas: {time_in_seconds} sekund"
    display_text(tekst, WHITE, FONT, 0, 250, center_x=True)
    pygame.draw.rect(SCREEN, BLUE, restart_button)
    display_text("RESTART", BACKGROUND, FONT, 0, restart_button.y + 13, center_x=True)

def reset_simulation():
    global simulation_started, start_ticks, seconds_since_start, final_time, agents_list
    global wall_group, door_group, exit_group, potential_exit_group, walls, doors, exits
    global active_agents

    simulation_started = False
    start_ticks = 0
    seconds_since_start = 0
    final_time = None
    active_agents = 0

    wall_group.empty()
    door_group.empty()
    exit_group.empty()
    potential_exit_group.empty()
    walls.clear()
    doors.clear()
    exits.clear()
    agents_list.clear()

    # Rebuild the map layout from the initial text file data
    for row, tiles in enumerate(building_data):
        for col, tile in enumerate(tiles):
            if tile == "1":
                wall = Walls(row, col, BLUE)
                walls.append([row, col])
                wall_group.add(wall)
            elif tile == "D":
                door = Walls(row, col, GREEN)
                doors.append([row, col])
                door_group.add(door)
            elif tile == "E":
                exit = Walls(row, col, RED)
                exits.append([row, col])
                exit_group.add(exit)
            elif tile == "P":
                p_exit = Walls(row, col, DARK_RED)
                potential_exit_group.add(p_exit)

class Agent:
    def __init__(self):
        self.pos = agents_position()
        self.x = self.pos[0]
        self.y = self.pos[1]

        self.image = pygame.Surface((tile_size, tile_size))
        self.image.fill(YELLOW)
        self.rect = self.image.get_rect()
        self.rect.x = self.x * tile_size
        self.rect.y = self.y * tile_size

        self.active = True          
        self.final_target = None    
        self.immediate_target = None
        self.in_room = False

    def initialize_targets(self):
        # Calculate actual path distance to find the closest main exit
        min_dist = float('inf')
        self.final_target = None
        
        for ex in exits:
            dist = get_bfs_distance([self.x, self.y], ex, walls)
            if dist < min_dist:
                min_dist = dist
                self.final_target = ex
                
        # Failsafe if no exit is reachable
        if self.final_target is None and exits:
             self.final_target = exits[0]

        # Check if spawned inside a specific room zone
        area = building_data[self.x][self.y]
        if area in ROOM_DOORS:
            self.immediate_target = ROOM_DOORS[area]
            self.in_room = True
        else:
            self.immediate_target = self.final_target
            self.in_room = False

    def update(self):
        if self.active:
            self.rect.x = self.x * tile_size
            self.rect.y = self.y * tile_size
            SCREEN.blit(self.image, self.rect)
    
    def move(self, all_agents):
        if not self.active:
            return

        # Handle successful evacuation
        if [self.x, self.y] in exits:
            self.active = False 
            return

        # Switch target to main exit if room door is reached
        if self.in_room and [self.x, self.y] in doors:
            self.in_room = False
            self.immediate_target = self.final_target 

        best_move = get_next_move_bfs([self.x, self.y], self.immediate_target, walls)

        if not best_move:
            return 

        # Collision detection: wait if another agent occupies the next tile
        for other in all_agents:
            if other != self and other.active and [other.x, other.y] == best_move:
                return 

        self.x = best_move[0]
        self.y = best_move[1]

class Walls(pygame.sprite.Sprite):
    def __init__(self, x, y, color):
        super().__init__()
        self.x = x
        self.y = y
        self.color = color
        self.image = pygame.Surface((tile_size, tile_size))
        self.image.fill(self.color)
        self.rect = self.image.get_rect()
        self.rect.x = self.x * tile_size
        self.rect.y = self.y * tile_size

with open("building.txt", "r") as building:
    for line in building:
        building_data.append(line)

reset_simulation() 

# MAIN LOOP
run = True
while run:
    clock.tick(FPS)
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            run = False

        if event.type == pygame.MOUSEBUTTONDOWN:
            if not simulation_started:
                # Handle agent quantity limits
                if btn_minus.collidepoint(event.pos):
                    num_agents = max(5, num_agents - 5) 
                elif btn_plus.collidepoint(event.pos):
                    num_agents = min(150, num_agents + 5) 
                
                elif button.collidepoint(event.pos):
                    # Turn unclicked potential exits into solid walls
                    for p_exit in potential_exit_group:
                        new_wall = Walls(p_exit.x, p_exit.y, BLUE)
                        wall_group.add(new_wall)
                        walls.append([p_exit.x, p_exit.y])
                    potential_exit_group.empty()

                    simulation_started = True
                    start_ticks = pygame.time.get_ticks()

                    agents_list = [Agent() for _ in range(num_agents)]
                    active_agents = len(agents_list)
                    
                    for a in agents_list:
                        a.initialize_targets()

                # Convert clicked potential exit into a real exit
                for p_exit in potential_exit_group:
                    if p_exit.rect.collidepoint(event.pos):
                        new_exit = Walls(p_exit.x, p_exit.y, RED)
                        exit_group.add(new_exit)
                        exits.append([p_exit.x, p_exit.y])
                        p_exit.kill()

            elif simulation_started and active_agents == 0:
                if restart_button.collidepoint(event.pos):
                    reset_simulation()

    if not simulation_started:
        start_evacuation_screen()
    else:
        draw_grid(tile_size)
        wall_group.draw(SCREEN)
        door_group.draw(SCREEN)
        exit_group.draw(SCREEN)

        active_agents = 0
        current_time = pygame.time.get_ticks()
        
        # Execute movement logic only on specific time intervals
        should_move = False
        if current_time - last_move_time > move_delay:
            should_move = True
            last_move_time = current_time 
        
        for a in agents_list:
            if should_move:
                a.move(agents_list)  
            a.update()               
            if a.active:
                active_agents += 1

        if active_agents > 0:
            seconds_since_start = (pygame.time.get_ticks() - start_ticks) // 1000
            display_text(f"Czas trwania: {seconds_since_start} sekund", WHITE, FONT, 5, 2)
            display_text(f"Pozostala liczba ludzi: {active_agents}", WHITE, FONT, 380, 2)
        else:
            # Freeze final time once evacuation is complete
            if final_time is None:
                final_time = seconds_since_start 
            end_evacuation_screen(final_time)

    pygame.display.update()

pygame.quit()