import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import socket
import threading
import json
import hashlib
from Crypto.Cipher import AES
import base64
import os
from datetime import datetime
import emoji

class SecureChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Secure Chat Application")
        self.root.geometry("800x600")
        
        # Encryption setup
        self.key = hashlib.sha256(b'secret_key').digest()  # In production, use proper key management
        
        # Network setup
        self.host = '127.0.0.1'
        self.port = 55555
        self.client_socket = None
        self.connected = False
        self.current_room = "General"
        
        # User data
        self.username = None
        self.password = None
        self.logged_in = False
        
        # GUI setup
        self.create_login_frame()
        
    def create_login_frame(self):
        """Create login/registration interface"""
        self.clear_window()
        
        login_frame = ttk.Frame(self.root, padding="20")
        login_frame.pack(fill="both", expand=True)
        
        ttk.Label(login_frame, text="Username:").grid(row=0, column=0, sticky="e", pady=5)
        self.username_entry = ttk.Entry(login_frame)
        self.username_entry.grid(row=0, column=1, pady=5)
        
        ttk.Label(login_frame, text="Password:").grid(row=1, column=0, sticky="e", pady=5)
        self.password_entry = ttk.Entry(login_frame, show="*")
        self.password_entry.grid(row=1, column=1, pady=5)
        
        btn_frame = ttk.Frame(login_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=10)
        
        login_btn = ttk.Button(btn_frame, text="Login", command=self.handle_login)
        login_btn.pack(side="left", padx=5)
        
        register_btn = ttk.Button(btn_frame, text="Register", command=self.handle_register)
        register_btn.pack(side="left", padx=5)
        
    def create_chat_interface(self):
        """Create main chat interface"""
        self.clear_window()
        
        # Main container
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill="both", expand=True)
        
        # Sidebar with rooms and users
        sidebar_frame = ttk.Frame(main_frame, width=150)
        sidebar_frame.pack(side="left", fill="y")
        
        # Rooms list
        ttk.Label(sidebar_frame, text="Chat Rooms").pack(pady=5)
        self.rooms_list = tk.Listbox(sidebar_frame)
        self.rooms_list.pack(fill="both", expand=True, padx=5, pady=5)
        self.rooms_list.insert("end", "General")
        self.rooms_list.bind("<<ListboxSelect>>", self.change_room)
        
        # Online users
        ttk.Label(sidebar_frame, text="Online Users").pack(pady=5)
        self.users_list = tk.Listbox(sidebar_frame)
        self.users_list.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Chat area
        chat_frame = ttk.Frame(main_frame)
        chat_frame.pack(side="right", fill="both", expand=True)
        
        # Message display
        self.chat_display = scrolledtext.ScrolledText(chat_frame, wrap=tk.WORD, state='disabled')
        self.chat_display.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Message input
        input_frame = ttk.Frame(chat_frame)
        input_frame.pack(fill="x", padx=5, pady=5)
        
        self.message_entry = ttk.Entry(input_frame)
        self.message_entry.pack(side="left", fill="x", expand=True)
        self.message_entry.bind("<Return>", self.send_message)
        
        # Emoji button
        emoji_btn = ttk.Button(input_frame, text="😊", command=self.open_emoji_picker)
        emoji_btn.pack(side="left", padx=5)
        
        # Send button
        send_btn = ttk.Button(input_frame, text="Send", command=self.send_message)
        send_btn.pack(side="left", padx=5)
        
        # Connect to server
        self.connect_to_server()
        
    def open_emoji_picker(self):
        """Open emoji picker dialog"""
        emoji_window = tk.Toplevel(self.root)
        emoji_window.title("Select Emoji")
        
        popular_emojis = ["😀", "😂", "😍", "👍", "❤️", "🙏", "🎉", "🔥"]
        
        for i, em in enumerate(popular_emojis):
            btn = ttk.Button(emoji_window, text=em, 
                           command=lambda e=em: self.insert_emoji(e, emoji_window))
            btn.grid(row=i//5, column=i%5, padx=2, pady=2)
            
    def insert_emoji(self, emoji_char, window):
        """Insert selected emoji into message"""
        current = self.message_entry.get()
        self.message_entry.delete(0, tk.END)
        self.message_entry.insert(0, current + emoji_char)
        window.destroy()
        
    def connect_to_server(self):
        """Establish connection to chat server"""
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((self.host, self.port))
            self.connected = True
            
            # Send authentication
            auth_data = {
                'username': self.username,
                'password': self.password,
                'action': 'login'
            }
            self.send_encrypted(auth_data)
            
            # Start receive thread
            receive_thread = threading.Thread(target=self.receive_messages)
            receive_thread.daemon = True
            receive_thread.start()
            
        except Exception as e:
            messagebox.showerror("Connection Error", f"Failed to connect to server: {str(e)}")
            
    def receive_messages(self):
        """Handle incoming messages from server"""
        while self.connected:
            try:
                encrypted_data = self.client_socket.recv(4096)
                if not encrypted_data:
                    break
                    
                data = self.decrypt_message(encrypted_data)
                self.process_server_message(data)
                
            except Exception as e:
                print(f"Error receiving message: {str(e)}")
                self.connected = False
                break
                
    def process_server_message(self, data):
        """Process message from server"""
        if data.get('type') == 'message':
            self.display_message(data['sender'], data['content'], data['timestamp'])
        elif data.get('type') == 'user_list':
            self.update_user_list(data['users'])
        elif data.get('type') == 'room_list':
            self.update_room_list(data['rooms'])
        elif data.get('type') == 'notification':
            self.show_notification(data['message'])
            
    def display_message(self, sender, content, timestamp):
        """Display message in chat window"""
        self.chat_display.config(state='normal')
        self.chat_display.insert('end', f"[{timestamp}] {sender}: {content}\n")
        self.chat_display.config(state='disabled')
        self.chat_display.see('end')
        
    def update_user_list(self, users):
        """Update online users list"""
        self.users_list.delete(0, tk.END)
        for user in users:
            self.users_list.insert(tk.END, user)
            
    def update_room_list(self, rooms):
        """Update available rooms list"""
        self.rooms_list.delete(0, tk.END)
        for room in rooms:
            self.rooms_list.insert(tk.END, room)
            
    def show_notification(self, message):
        """Show system notification"""
        self.root.after(0, lambda: messagebox.showinfo("Notification", message))
        
    def send_message(self, event=None):
        """Send message to server"""
        message = self.message_entry.get()
        if message and self.connected:
            message_data = {
                'type': 'message',
                'sender': self.username,
                'content': message,
                'room': self.current_room,
                'timestamp': datetime.now().strftime("%H:%M:%S")
            }
            self.send_encrypted(message_data)
            self.message_entry.delete(0, tk.END)
            
    def change_room(self, event):
        """Change current chat room"""
        selection = self.rooms_list.curselection()
        if selection:
            self.current_room = self.rooms_list.get(selection[0])
            self.chat_display.config(state='normal')
            self.chat_display.delete('1.0', tk.END)
            self.chat_display.config(state='disabled')
            
            if self.connected:
                room_data = {
                    'type': 'change_room',
                    'room': self.current_room
                }
                self.send_encrypted(room_data)
                
    def encrypt_message(self, data):
        """Encrypt message data"""
        cipher = AES.new(self.key, AES.MODE_EAX)
        ciphertext, tag = cipher.encrypt_and_digest(json.dumps(data).encode('utf-8'))
        encrypted_data = cipher.nonce + tag + ciphertext
        return encrypted_data
        
    def decrypt_message(self, encrypted_data):
        """Decrypt received message"""
        nonce = encrypted_data[:16]
        tag = encrypted_data[16:32]
        ciphertext = encrypted_data[32:]
        
        cipher = AES.new(self.key, AES.MODE_EAX, nonce=nonce)
        decrypted = cipher.decrypt_and_verify(ciphertext, tag)
        return json.loads(decrypted.decode('utf-8'))
        
    def send_encrypted(self, data):
        """Send encrypted data to server"""
        try:
            encrypted = self.encrypt_message(data)
            self.client_socket.send(encrypted)
        except Exception as e:
            print(f"Error sending message: {str(e)}")
            
    def handle_login(self):
        """Handle login attempt"""
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Username and password are required")
            return
            
        # In a real app, this would verify with server
        self.username = username
        self.password = hashlib.sha256(password.encode()).hexdigest()
        self.logged_in = True
        
        self.create_chat_interface()
        
    def handle_register(self):
        """Handle registration attempt"""
        username = self.username_entry.get()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Username and password are required")
            return
            
        # In a real app, this would register with server
        messagebox.showinfo("Success", "Registration successful! Please login.")
        
    def clear_window(self):
        """Clear all widgets from window"""
        for widget in self.root.winfo_children():
            widget.destroy()
            
    def on_closing(self):
        """Handle window closing"""
        if self.connected:
            self.client_socket.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = SecureChatApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()