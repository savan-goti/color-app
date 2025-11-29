import pygame
import random
import time
import sys
import sqlite3
import datetime
import requests

SERVER_URL = "http://127.0.0.1:5000"

# Initialize Pygame
pygame.init()

# Default Dimensions
WIDTH, HEIGHT = 400, 800 

# Colors (Refined based on Screenshots)
BG_COLOR = (20, 22, 40)       # Dark Navy Background
CARD_COLOR = (30, 35, 65)     # Lighter Navy for Cards/Inputs
TEXT_COLOR = (240, 240, 240)  # White
ACCENT_COLOR = (233, 69, 96)  # Pinkish Red (not heavily used in screenshots, but good for focus)

# Button Colors
RED_BTN = (231, 76, 60)       # Red
GREEN_BTN = (46, 204, 113)    # Green
VIOLET_BTN = (155, 89, 182)   # Violet
BLUE_BTN = (52, 152, 219)     # Blue
DARK_BTN = (25, 30, 55)       # Dark button for quick amounts

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GREY_LABEL = (180, 180, 180)

# Fonts
def get_font(size, bold=True):
    return pygame.font.SysFont('Arial', size, bold=bold)

# Setup Screen
screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
pygame.display.set_caption("Color Trading Game")

class Button:
    def __init__(self, x, y, width, height, color, text, text_color=WHITE, font_size=20, border_radius=12):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        self.text = text
        self.text_color = text_color
        self.font_size = font_size
        self.font = get_font(font_size)
        self.border_radius = border_radius

    def update_rect(self, x, y, width, height, font_size=None):
        self.rect = pygame.Rect(x, y, width, height)
        if font_size:
            self.font_size = font_size
            self.font = get_font(font_size)

    def draw(self, surface):
        # Shadow/3D effect
        shadow_rect = self.rect.copy()
        shadow_rect.y += 3
        pygame.draw.rect(surface, (0,0,0, 80), shadow_rect, border_radius=self.border_radius)
        
        # Hover effect
        mouse_pos = pygame.mouse.get_pos()
        color = self.color
        if self.rect.collidepoint(mouse_pos):
             # Lighten the color slightly for hover
             color = (min(self.color[0] + 20, 255), min(self.color[1] + 20, 255), min(self.color[2] + 20, 255))

        pygame.draw.rect(surface, color, self.rect, border_radius=self.border_radius)
        text_surf = self.font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

class InputBox:
    def __init__(self, x, y, w, h, text='', is_password=False):
        self.rect = pygame.Rect(x, y, w, h)
        self.color_inactive = (50, 55, 80) # Darker border/bg
        self.color_active = (80, 150, 250) # Blue highlight
        self.bg_color = CARD_COLOR
        self.color = self.color_inactive
        self.text = text
        self.is_password = is_password
        self.font = get_font(24, bold=False)
        self.render_text()
        self.active = False

    def render_text(self):
        display_text = '*' * len(self.text) if self.is_password else self.text
        self.txt_surface = self.font.render(display_text, True, TEXT_COLOR)

    def update_rect(self, x, y, w, h):
        self.rect = pygame.Rect(x, y, w, h)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.active = not self.active
            else:
                self.active = False
            self.color = self.color_active if self.active else self.color_inactive
        if event.type == pygame.KEYDOWN:
            if self.active:
                if event.key == pygame.K_RETURN:
                    self.active = False
                    self.color = self.color_inactive
                elif event.key == pygame.K_BACKSPACE:
                    self.text = self.text[:-1]
                else:
                    # Allow alphanumeric and some symbols
                    if len(event.unicode) > 0 and event.unicode.isprintable():
                        self.text += event.unicode
                self.render_text()

    def draw(self, screen):
        # Background
        pygame.draw.rect(screen, self.bg_color, self.rect, border_radius=10) 
        # Border
        pygame.draw.rect(screen, self.color, self.rect, 2, border_radius=10)
        
        # Text with padding
        screen.blit(self.txt_surface, (self.rect.x + 10, self.rect.y + 10))

    def get_value(self):
        try:
            return int(self.text)
        except ValueError:
            return 0
            
    def get_text(self):
        return self.text

    def set_value(self, value):
        self.text = str(value)
        self.render_text()

class UserManager:
    def __init__(self, db_name="users.db"):
        self.conn = sqlite3.connect(db_name)
        self.create_table()

    def create_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT,
                balance INTEGER
            )
        ''')
        self.conn.commit()

    def register(self, username, password):
        cursor = self.conn.cursor()
        try:
            cursor.execute("INSERT INTO users (username, password, balance) VALUES (?, ?, ?)", (username, password, 1000))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def login(self, username, password):
        cursor = self.conn.cursor()
        cursor.execute("SELECT password, balance FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        if row and row[0] == password:
            return row[1] # Return balance
        return None

    def update_balance(self, username, new_balance):
        cursor = self.conn.cursor()
        cursor.execute("UPDATE users SET balance = ? WHERE username = ?", (new_balance, username))
        self.conn.commit()

    def change_password(self, username, old_password, new_password):
        cursor = self.conn.cursor()
        cursor.execute("SELECT password FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        if row and row[0] == old_password:
            cursor.execute("UPDATE users SET password = ? WHERE username = ?", (new_password, username))
            self.conn.commit()
            return True
        return False

    def record_bet(self, username, period_id, bet_choice, bet_amount, win_amount, is_win):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO user_bets (username, period_id, bet_choice, bet_amount, win_amount, is_win)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (username, period_id, bet_choice, bet_amount, win_amount, is_win))
        self.conn.commit()
    
    def update_bet_result(self, username, period_id, bet_choice, win_amount, is_win):
        """Update an existing bet record with the win/loss result"""
        cursor = self.conn.cursor()
        cursor.execute('''
            UPDATE user_bets 
            SET win_amount = ?, is_win = ?
            WHERE username = ? AND period_id = ? AND bet_choice = ?
        ''', (win_amount, is_win, username, period_id, bet_choice))
        self.conn.commit()

class LoginScreen:
    def __init__(self, user_manager):
        self.user_manager = user_manager
        self.width, self.height = WIDTH, HEIGHT
        self.username_box = InputBox(0, 0, 300, 50, text='user')
        self.password_box = InputBox(0, 0, 300, 50, text='1234', is_password=True)
        self.btn_login = Button(0, 0, 250, 55, GREEN_BTN, "Login", font_size=24)
        self.btn_goto_register = Button(0, 0, 250, 55, BLUE_BTN, "Register", font_size=24)
        self.message = ""
        self.resize_ui(WIDTH, HEIGHT)

    def resize_ui(self, w, h):
        self.width, self.height = w, h
        center_x = w // 2
        start_y = h // 3
        
        self.username_box.update_rect(center_x - 150, start_y, 300, 50)
        self.password_box.update_rect(center_x - 150, start_y + 90, 300, 50) # Increased gap for label
        self.btn_login.update_rect(center_x - 125, start_y + 180, 250, 55)
        self.btn_goto_register.update_rect(center_x - 125, start_y + 250, 250, 55)

    def handle_event(self, event):
        self.username_box.handle_event(event)
        self.password_box.handle_event(event)
        
        if event.type == pygame.VIDEORESIZE:
            self.resize_ui(event.w, event.h)
            
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.btn_login.is_clicked(event.pos):
                username = self.username_box.get_text()
                password = self.password_box.get_text()
                balance = self.user_manager.login(username, password)
                if balance is not None:
                    return "GAME", username, balance
                else:
                    self.message = "Invalid Credentials"
            
            if self.btn_goto_register.is_clicked(event.pos):
                return "REGISTER", None, None
        
        return None, None, None

    def update(self):
        pass

    def draw(self):
        screen.fill(BG_COLOR)
        
        # Title
        title_font = get_font(56, bold=True)
        title_surf = title_font.render("Login", True, TEXT_COLOR)
        title_rect = title_surf.get_rect(center=(self.width//2, self.height//6))
        screen.blit(title_surf, title_rect)
        
        # Labels
        lbl_font = get_font(22, bold=True)
        u_surf = lbl_font.render("Username:", True, TEXT_COLOR)
        screen.blit(u_surf, (self.username_box.rect.x, self.username_box.rect.y - 30))
        
        p_surf = lbl_font.render("Password:", True, TEXT_COLOR)
        screen.blit(p_surf, (self.password_box.rect.x, self.password_box.rect.y - 30))
        
        self.username_box.draw(screen)
        self.password_box.draw(screen)
        self.btn_login.draw(screen)
        self.btn_goto_register.draw(screen)
        
        if self.message:
            msg_font = get_font(20)
            msg_surf = msg_font.render(self.message, True, RED_BTN)
            msg_rect = msg_surf.get_rect(center=(self.width//2, self.height - 50))
            screen.blit(msg_surf, msg_rect)
        
        pygame.display.flip()

class RegisterScreen:
    def __init__(self, user_manager):
        self.user_manager = user_manager
        self.width, self.height = WIDTH, HEIGHT
        self.username_box = InputBox(0, 0, 300, 50, text='')
        self.password_box = InputBox(0, 0, 300, 50, text='', is_password=True)
        self.confirm_box = InputBox(0, 0, 300, 50, text='', is_password=True)
        self.btn_register = Button(0, 0, 250, 55, GREEN_BTN, "Register", font_size=24)
        self.btn_goto_login = Button(0, 0, 250, 55, BLUE_BTN, "Back to Login", font_size=24)
        self.message = ""
        self.resize_ui(WIDTH, HEIGHT)

    def resize_ui(self, w, h):
        self.width, self.height = w, h
        center_x = w // 2
        start_y = h // 5
        
        self.username_box.update_rect(center_x - 150, start_y, 300, 50)
        self.password_box.update_rect(center_x - 150, start_y + 90, 300, 50)
        self.confirm_box.update_rect(center_x - 150, start_y + 180, 300, 50)
        self.btn_register.update_rect(center_x - 125, start_y + 270, 250, 55)
        self.btn_goto_login.update_rect(center_x - 125, start_y + 340, 250, 55)

    def handle_event(self, event):
        self.username_box.handle_event(event)
        self.password_box.handle_event(event)
        self.confirm_box.handle_event(event)
        
        if event.type == pygame.VIDEORESIZE:
            self.resize_ui(event.w, event.h)
            
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.btn_register.is_clicked(event.pos):
                username = self.username_box.get_text()
                password = self.password_box.get_text()
                confirm = self.confirm_box.get_text()
                
                if not username or not password:
                    self.message = "Fill all fields"
                elif password != confirm:
                    self.message = "Passwords do not match"
                else:
                    if self.user_manager.register(username, password):
                        self.message = "Success! Please Login."
                        return "LOGIN", None, None 
                    else:
                        self.message = "Username taken"
            
            if self.btn_goto_login.is_clicked(event.pos):
                return "LOGIN", None, None
        
        return None, None, None

    def update(self):
        pass

    def draw(self):
        screen.fill(BG_COLOR)
        
        title_font = get_font(56, bold=True)
        title_surf = title_font.render("Register", True, TEXT_COLOR)
        title_rect = title_surf.get_rect(center=(self.width//2, self.height//10))
        screen.blit(title_surf, title_rect)
        
        lbl_font = get_font(22, bold=True)
        u_surf = lbl_font.render("Username:", True, TEXT_COLOR)
        screen.blit(u_surf, (self.username_box.rect.x, self.username_box.rect.y - 30))
        
        p_surf = lbl_font.render("Password:", True, TEXT_COLOR)
        screen.blit(p_surf, (self.password_box.rect.x, self.password_box.rect.y - 30))
        
        c_surf = lbl_font.render("Confirm:", True, TEXT_COLOR)
        screen.blit(c_surf, (self.confirm_box.rect.x, self.confirm_box.rect.y - 30))
        
        self.username_box.draw(screen)
        self.password_box.draw(screen)
        self.confirm_box.draw(screen)
        self.btn_register.draw(screen)
        self.btn_goto_login.draw(screen)
        
        if self.message:
            msg_font = get_font(20)
            msg_surf = msg_font.render(self.message, True, RED_BTN if "Success" not in self.message else GREEN_BTN)
            msg_rect = msg_surf.get_rect(center=(self.width//2, self.height - 50))
            screen.blit(msg_surf, msg_rect)
        
        pygame.display.flip()

class ProfileScreen:
    def __init__(self, user_manager, username, balance):
        self.user_manager = user_manager
        self.username = username
        self.balance = balance
        self.width, self.height = WIDTH, HEIGHT
        
        self.old_pass_box = InputBox(0, 0, 300, 50, text='', is_password=True)
        self.new_pass_box = InputBox(0, 0, 300, 50, text='', is_password=True)
        
        self.btn_update = Button(0, 0, 250, 55, GREEN_BTN, "Update Password", font_size=22)
        self.btn_logout = Button(0, 0, 250, 55, RED_BTN, "Logout", font_size=22)
        self.btn_back = Button(0, 0, 250, 55, BLUE_BTN, "Back to Game", font_size=22)
        
        self.message = ""
        self.resize_ui(WIDTH, HEIGHT)

    def resize_ui(self, w, h):
        self.width, self.height = w, h
        center_x = w // 2
        start_y = h // 4
        
        self.old_pass_box.update_rect(center_x - 150, start_y + 50, 300, 50)
        self.new_pass_box.update_rect(center_x - 150, start_y + 140, 300, 50)
        
        self.btn_update.update_rect(center_x - 125, start_y + 220, 250, 55)
        self.btn_logout.update_rect(center_x - 125, start_y + 290, 250, 55)
        self.btn_back.update_rect(center_x - 125, start_y + 360, 250, 55)

    def handle_event(self, event):
        self.old_pass_box.handle_event(event)
        self.new_pass_box.handle_event(event)
        
        if event.type == pygame.VIDEORESIZE:
            self.resize_ui(event.w, event.h)
            
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.btn_update.is_clicked(event.pos):
                old_pass = self.old_pass_box.get_text()
                new_pass = self.new_pass_box.get_text()
                
                if not old_pass or not new_pass:
                    self.message = "Fill all fields"
                else:
                    if self.user_manager.change_password(self.username, old_pass, new_pass):
                        self.message = "Password Updated!"
                        self.old_pass_box.set_value("")
                        self.new_pass_box.set_value("")
                    else:
                        self.message = "Incorrect Old Password"
            
            if self.btn_logout.is_clicked(event.pos):
                return "LOGIN", None, None
            
            if self.btn_back.is_clicked(event.pos):
                return "GAME", self.username, self.balance
                
        return None, None, None

    def update(self):
        pass

    def draw(self):
        screen.fill(BG_COLOR)
        
        title_font = get_font(48, bold=True)
        title_surf = title_font.render("Manage Profile", True, TEXT_COLOR)
        title_rect = title_surf.get_rect(center=(self.width//2, self.height//8))
        screen.blit(title_surf, title_rect)
        
        info_font = get_font(28)
        user_surf = info_font.render(f"User: {self.username}", True, ACCENT_COLOR)
        screen.blit(user_surf, (self.width//2 - 150, self.height//8 + 60))
        
        lbl_font = get_font(22, bold=True)
        op_surf = lbl_font.render("Old Password:", True, TEXT_COLOR)
        screen.blit(op_surf, (self.old_pass_box.rect.x, self.old_pass_box.rect.y - 30))
        
        np_surf = lbl_font.render("New Password:", True, TEXT_COLOR)
        screen.blit(np_surf, (self.new_pass_box.rect.x, self.new_pass_box.rect.y - 30))
        
        self.old_pass_box.draw(screen)
        self.new_pass_box.draw(screen)
        self.btn_update.draw(screen)
        self.btn_logout.draw(screen)
        self.btn_back.draw(screen)
        
        if self.message:
            msg_font = get_font(20)
            msg_surf = msg_font.render(self.message, True, GREEN_BTN if "Updated" in self.message else RED_BTN)
            msg_rect = msg_surf.get_rect(center=(self.width//2, self.height - 50))
            screen.blit(msg_surf, msg_rect)
        
        pygame.display.flip()

class Game:
    def __init__(self, user_manager, username, balance):
        self.user_manager = user_manager
        self.username = username
        self.balance = balance
        self.current_bet_amount = 0
        self.current_bet = None 
        self.result = None
        self.message = "Place your bet!"
        self.history = []
        
        self.period_id = ""
        self.time_left = 30
        self.bet_period_id = None
        
        self.last_poll_time = 0
        self.last_settings_poll = 0
        
        # Game settings (will be fetched from server)
        self.red_multiplier = 2.0
        self.green_multiplier = 2.0
        self.violet_multiplier = 4.5
        self.min_bet = 10
        self.max_bet = 10000
        self.game_active = True
        
        self.fetch_history()
        self.fetch_settings()  # Fetch initial settings
        
        self.btn_red = Button(0, 0, 0, 0, RED_BTN, f"Red ({self.red_multiplier}x)")
        self.btn_violet = Button(0, 0, 0, 0, VIOLET_BTN, f"Violet ({self.violet_multiplier}x)")
        self.btn_green = Button(0, 0, 0, 0, GREEN_BTN, f"Green ({self.green_multiplier}x)")
        self.btn_cancel = Button(0, 0, 0, 0, RED_BTN, "Cancel Bet", WHITE, 18)
        self.btn_profile = Button(0, 0, 0, 0, BLUE_BTN, "Profile", WHITE, 16)
        self.btn_logout = Button(0, 0, 0, 0, RED_BTN, "Logout", WHITE, 16)
        self.input_box = InputBox(0, 0, 0, 0, text='0')
        self.amount_buttons = []
        
        self.resize_ui(WIDTH, HEIGHT)
    
    def fetch_settings(self):
        """Fetch current game settings from the server"""
        try:
            resp = requests.get(f"{SERVER_URL}/api/settings")
            if resp.status_code == 200:
                settings = resp.json()
                self.red_multiplier = settings.get('red_multiplier', 2.0)
                self.green_multiplier = settings.get('green_multiplier', 2.0)
                self.violet_multiplier = settings.get('violet_multiplier', 4.5)
                self.min_bet = settings.get('min_bet', 10)
                self.max_bet = settings.get('max_bet', 10000)
                self.game_active = settings.get('game_active', True)
                
                # Update button labels with new multipliers
                self.btn_red.text = f"Red ({self.red_multiplier}x)"
                self.btn_green.text = f"Green ({self.green_multiplier}x)"
                self.btn_violet.text = f"Violet ({self.violet_multiplier}x)"
                
                print(f"Settings updated: Red={self.red_multiplier}x, Green={self.green_multiplier}x, Violet={self.violet_multiplier}x")
        except Exception as e:
            print(f"Error fetching settings: {e}")

        
    def resize_ui(self, w, h):
        self.width = w
        self.height = h
        self.is_portrait = h > w
        
        padding = 20
        
        # --- Layout Calculations ---
        
        # 1. Top Bar (Timer & Balance)
        self.top_bar_h = 150 # Increased for new layout
        
        # 2. Result Area
        self.result_h = int(h * 0.2) # Larger card
        self.result_y = self.top_bar_h + padding
        
        # 3. Betting Buttons Area
        self.bet_area_h = int(h * 0.12)
        self.bet_area_y = self.result_y + self.result_h + padding + 20
        
        # Button sizing
        if self.is_portrait:
            btn_w = (w - 4 * padding) // 3
            btn_h = 60
            btn_y = self.bet_area_y
            
            self.btn_red.update_rect(padding, btn_y, btn_w, btn_h, 18)
            self.btn_violet.update_rect(padding + btn_w + padding, btn_y, btn_w, btn_h, 18)
            self.btn_green.update_rect(padding + 2 * (btn_w + padding), btn_y, btn_w, btn_h, 18)
        else:
            # Landscape: Center them
            btn_w = int(w * 0.2)
            btn_h = 60
            start_x = (w - (3 * btn_w + 2 * padding)) // 2
            btn_y = self.bet_area_y
            
            self.btn_red.update_rect(start_x, btn_y, btn_w, btn_h, 20)
            self.btn_violet.update_rect(start_x + btn_w + padding, btn_y, btn_w, btn_h, 20)
            self.btn_green.update_rect(start_x + 2 * (btn_w + padding), btn_y, btn_w, btn_h, 20)

        # 4. Input & Quick Bets
        self.input_area_y = self.bet_area_y + btn_h + 40
        
        input_w = 250
        input_h = 50
        input_x = (w - input_w) // 2
        self.input_box.update_rect(input_x, self.input_area_y, input_w, input_h)
        
        # Quick Buttons
        amounts = [10, 20, 50, 100, 500, 1000]
        q_btn_w = (w - 5 * padding) // 3 if self.is_portrait else 100
        q_btn_h = 45
        q_start_y = self.input_area_y + input_h + 20
        
        self.amount_buttons = []
        cols = 3
        
        start_x = (w - (cols * q_btn_w + (cols-1)*10)) // 2
        
        for i, amt in enumerate(amounts):
            r = i // cols
            c = i % cols
            bx = start_x + c * (q_btn_w + 10)
            by = q_start_y + r * (q_btn_h + 10)
            btn = Button(bx, by, q_btn_w, q_btn_h, CARD_COLOR, str(amt), TEXT_COLOR, 18, border_radius=8)
            self.amount_buttons.append((btn, amt))
            
        # Cancel Button
        cancel_y = q_start_y + 2 * (q_btn_h + 10) + 10
        cancel_w = 160
        cancel_h = 45
        cancel_x = (w - cancel_w) // 2
        self.btn_cancel.update_rect(cancel_x, cancel_y, cancel_w, cancel_h)

        # Top Bar Layout
        # Profile (Top Left)
        self.btn_profile.update_rect(20, 20, 100, 40)
        
        # Logout (Top Right)
        self.btn_logout.update_rect(w - 120, 20, 100, 40)

    def fetch_history(self):
        try:
            resp = requests.get(f"{SERVER_URL}/api/history")
            if resp.status_code == 200:
                data = resp.json()
                self.history = []
                for item in data:
                    c_str = item['color']
                    if c_str == "RED": color = RED_BTN
                    elif c_str == "GREEN": color = GREEN_BTN
                    elif c_str == "VIOLET": color = VIOLET_BTN
                    else: color = GREY_LABEL
                    self.history.append(color)
                self.history.reverse() # Oldest first
        except Exception as e:
            print(f"Error fetching history: {e}")

    def update(self):
        # Local decrement for smooth animation (approx 60 FPS)
        self.time_left -= 1/60
        if self.time_left < 0: self.time_left = 0

        # Fetch settings every 5 seconds
        if time.time() - self.last_settings_poll > 5.0:
            self.last_settings_poll = time.time()
            self.fetch_settings()

        if time.time() - self.last_poll_time > 1.0:
            self.last_poll_time = time.time()
            try:
                resp = requests.get(f"{SERVER_URL}/api/state")
                if resp.status_code == 200:
                    state = resp.json()
                    server_period = state['period_id']
                    # Sync time but allow for some latency compensation if needed
                    # For now just trust server time
                    self.time_left = state['time_left']
                    
                    if self.period_id and server_period != self.period_id:
                        # Round ended
                        self.fetch_history()
                        self.update_game_result()
                        if self.current_bet and self.bet_period_id == self.period_id:
                            self.check_win()
                        
                        # Reset bet if it was for the old period
                        if self.bet_period_id == self.period_id:
                             self.current_bet = None
                             self.current_bet_amount = 0
                    
                    self.period_id = server_period
            except Exception as e:
                print(f"Connection error: {e}")

    def update_game_result(self):
        if not self.history: return
        last_color = self.history[-1]
        
        outcome = "Red" # Default
        if last_color == RED_BTN: outcome = "Red"
        elif last_color == GREEN_BTN: outcome = "Green"
        elif last_color == VIOLET_BTN: outcome = "Violet"
        
        self.result = outcome

    def check_win(self):
        if not self.result: return
        outcome = self.result
        
        bet_val = self.current_bet_amount
        if self.balance >= bet_val:
            self.balance -= bet_val
            win = False
            payout = 0
            if self.current_bet == outcome:
                win = True
                # Use dynamic multipliers based on outcome
                if outcome == "Red":
                    payout = bet_val * self.red_multiplier
                elif outcome == "Green":
                    payout = bet_val * self.green_multiplier
                elif outcome == "Violet":
                    payout = bet_val * self.violet_multiplier
            
            if win:
                self.balance += payout
                self.message = f"WON! +${int(payout)}"
            else:
                self.message = f"LOST -${bet_val}"
            
            self.user_manager.update_balance(self.username, self.balance)
            
            # Update the existing bet record with the result
            bet_choice_db = self.current_bet.upper()
            self.user_manager.update_bet_result(
                self.username, 
                self.period_id, 
                bet_choice_db, 
                payout if win else 0, 
                win
            )
        else:
            self.message = "Insufficient Balance!"

    def draw(self):
        screen.fill(BG_COLOR)
        w, h = self.width, self.height
        
        # --- Top Bar ---
        # Draw Buttons first
        self.btn_profile.draw(screen)
        self.btn_logout.draw(screen)

        # Timer (Centered below buttons)
        timer_color = WHITE
        if self.time_left <= 5:
            timer_color = RED_BTN
            
        timer_font = get_font(60, bold=True)
        timer_surf = timer_font.render(f"{int(self.time_left)}s", True, timer_color)
        timer_rect = timer_surf.get_rect(center=(w // 4, 100))
        screen.blit(timer_surf, timer_rect)
        
        # Period ID (Below Timer)
        period_font = get_font(20)
        period_surf = period_font.render(f"Period: {self.period_id}", True, GREY_LABEL)
        period_rect = period_surf.get_rect(center=(w // 4, 140))
        screen.blit(period_surf, period_rect)
        
        # Balance (Centered below buttons)
        bal_font = get_font(40, bold=True)
        bal_surf = bal_font.render(f"${int(self.balance)}", True, GREEN_BTN)
        bal_rect = bal_surf.get_rect(center=(w * 3 // 4, 100))
        screen.blit(bal_surf, bal_rect)
        
        # --- Result / Message Area ---
        # Draw Card Background
        card_rect = pygame.Rect(20, self.result_y, w - 40, self.result_h)
        pygame.draw.rect(screen, CARD_COLOR, card_rect, border_radius=20)
        
        if self.result:
            res_font = get_font(56, bold=True)
            res_surf = res_font.render(self.result, True, TEXT_COLOR)
            res_rect = res_surf.get_rect(center=(w//2, self.result_y + self.result_h//3))
            screen.blit(res_surf, res_rect)
            
        msg_color = (200, 200, 200)
        if "WON" in self.message:
            msg_color = GREEN_BTN
        elif "LOST" in self.message or "Insufficient" in self.message or "valid" in self.message:
            msg_color = RED_BTN
            
        msg_font = get_font(28)
        msg_surf = msg_font.render(self.message, True, msg_color)
        msg_rect = msg_surf.get_rect(center=(w//2, self.result_y + 2*self.result_h//3))
        screen.blit(msg_surf, msg_rect)
        
        # --- Betting Buttons ---
        self.btn_red.draw(screen)
        self.btn_violet.draw(screen)
        self.btn_green.draw(screen)
        
        # --- Input Area ---
        # Label
        lbl_font = get_font(24, bold=True)
        lbl_surf = lbl_font.render("Place your bet", True, BLUE_BTN)
        lbl_rect = lbl_surf.get_rect(center=(w//2, self.input_area_y - 20))
        screen.blit(lbl_surf, lbl_rect)
        
        self.input_box.draw(screen)
        
        for btn, amt in self.amount_buttons:
            btn.draw(screen)
            
        # Cancel Button (Only if bet placed)
        if self.current_bet:
            self.btn_cancel.draw(screen)
            
        # --- History ---
        hist_y = h - 60
        hist_label = get_font(20).render("History", True, GREY_LABEL)
        screen.blit(hist_label, (20, hist_y - 25))
        
        start_hist_x = 20
        for i, color in enumerate(reversed(self.history)): # Show newest first
            x = start_hist_x + i * 35
            if x > w - 40: break
            pygame.draw.circle(screen, color, (x + 15, hist_y + 15), 12)
        
        # --- Game Paused Overlay ---
        if not self.game_active:
            # Semi-transparent overlay
            overlay = pygame.Surface((w, h))
            overlay.set_alpha(180)
            overlay.fill((0, 0, 0))
            screen.blit(overlay, (0, 0))
            
            # Paused message
            paused_font = get_font(48, bold=True)
            paused_surf = paused_font.render("GAME PAUSED", True, ACCENT_COLOR)
            paused_rect = paused_surf.get_rect(center=(w//2, h//2))
            screen.blit(paused_surf, paused_rect)
            
            info_font = get_font(20)
            info_surf = info_font.render("Game is currently inactive", True, TEXT_COLOR)
            info_rect = info_surf.get_rect(center=(w//2, h//2 + 50))
            screen.blit(info_surf, info_rect)

        pygame.display.flip()

    def handle_event(self, event):
        self.input_box.handle_event(event)
        
        if event.type == pygame.VIDEORESIZE:
            self.resize_ui(event.w, event.h)
        
        if event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            
            # Cancel Button
            if self.current_bet and self.btn_cancel.is_clicked(pos):
                self.current_bet = None
                self.current_bet_amount = 0
                self.message = "Bet Cancelled"
                return None, None, None
            
            # Profile Button
            if self.btn_profile.is_clicked(pos):
                return "PROFILE", self.username, self.balance

            # Logout Button
            if self.btn_logout.is_clicked(pos):
                return "LOGIN", None, None

            for btn, amt in self.amount_buttons:
                if btn.is_clicked(pos):
                    self.input_box.set_value(amt)
            
            if self.time_left > 5: 
                amount = self.input_box.get_value()
                
                if amount > 0:
                    # Validate betting limits
                    if amount < self.min_bet:
                        self.message = f"Minimum bet is ${self.min_bet}!"
                    elif amount > self.max_bet:
                        self.message = f"Maximum bet is ${self.max_bet}!"
                    elif amount > self.balance:
                        self.message = "Insufficient Balance!"
                    else:
                        bet_choice = None
                        if self.btn_red.is_clicked(pos):
                            bet_choice = "Red"
                        elif self.btn_green.is_clicked(pos):
                            bet_choice = "Green"
                        elif self.btn_violet.is_clicked(pos):
                            bet_choice = "Violet"
                        
                        if bet_choice:
                            self.current_bet = bet_choice
                            self.current_bet_amount = amount
                            self.bet_period_id = self.period_id
                            self.message = f"Bet ${amount} on {bet_choice}"
                            
                            # Record bet immediately to database (with is_win=False, will update later)
                            # Map color names to uppercase for database consistency
                            bet_choice_db = bet_choice.upper()
                            self.user_manager.record_bet(
                                self.username, 
                                self.period_id, 
                                bet_choice_db, 
                                amount, 
                                0,  # win_amount (will be updated after round ends)
                                False  # is_win (will be updated after round ends)
                            )
                else:
                    if self.btn_red.is_clicked(pos) or self.btn_green.is_clicked(pos) or self.btn_violet.is_clicked(pos):
                        self.message = "Enter valid bet amount!"
            else:
                if self.btn_red.is_clicked(pos) or self.btn_green.is_clicked(pos) or self.btn_violet.is_clicked(pos):
                     self.message = "Betting Closed (Last 5s)"
        
        return None, None, None

def main():
    clock = pygame.time.Clock()
    user_manager = UserManager()
    
    # Start with Login Screen
    current_screen = LoginScreen(user_manager)
    
    running = True
    while running:
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False
            
            # Delegate event handling to current screen
            # Expects return: new_state, user, balance
            new_state, user, balance = current_screen.handle_event(event)
            
            if new_state == "GAME":
                current_screen = Game(user_manager, user, balance)
            elif new_state == "LOGIN":
                current_screen = LoginScreen(user_manager)
            elif new_state == "REGISTER":
                current_screen = RegisterScreen(user_manager)
            elif new_state == "PROFILE":
                current_screen = ProfileScreen(user_manager, user, balance)
            
        if hasattr(current_screen, 'update'):
            current_screen.update()
        current_screen.draw()
        clock.tick(60)

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
