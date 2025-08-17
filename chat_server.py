import socket
import threading

class ChatServer:
    def __init__(self, host='127.0.0.1', port=55555):
        self.host = host
        self.port = port
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind((host, port))
        self.server.listen()
        self.clients = []
        self.nicknames = []
        
    def broadcast(self, message):
        """Send message to all connected clients"""
        for client in self.clients:
            client.send(message)
            
    def handle_client(self, client):
        """Handle individual client connections"""
        while True:
            try:
                message = client.recv(1024)
                self.broadcast(message)
            except:
                index = self.clients.index(client)
                self.clients.remove(client)
                client.close()
                nickname = self.nicknames[index]
                self.broadcast(f"{nickname} left the chat!".encode('ascii'))
                self.nicknames.remove(nickname)
                break
                
    def receive(self):
        """Accept new connections"""
        print("Server is running and listening...")
        while True:
            client, address = self.server.accept()
            print(f"Connected with {str(address)}")
            
            client.send('NICK'.encode('ascii'))
            nickname = client.recv(1024).decode('ascii')
            self.nicknames.append(nickname)
            self.clients.append(client)
            
            print(f"Nickname of client is {nickname}!")
            self.broadcast(f"{nickname} joined the chat!".encode('ascii'))
            client.send("Connected to server!".encode('ascii'))
            
            thread = threading.Thread(target=self.handle_client, args=(client,))
            thread.start()
            
    def start(self):
        """Start the server"""
        self.receive()

if __name__ == "__main__":
    server = ChatServer()
    server.start()