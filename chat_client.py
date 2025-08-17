import socket
import threading

class ChatClient:
    def __init__(self, host='127.0.0.1', port=55555):
        self.host = host
        self.port = port
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client.connect((host, port))
        
    def receive(self):
        """Handle incoming messages"""
        while True:
            try:
                message = self.client.recv(1024).decode('ascii')
                if message == 'NICK':
                    self.client.send(input("Choose your nickname: ").encode('ascii'))
                else:
                    print(message)
            except:
                print("An error occurred!")
                self.client.close()
                break
                
    def write(self):
        """Handle outgoing messages"""
        while True:
            message = f"{nickname}: {input('')}"
            self.client.send(message.encode('ascii'))
            
    def start(self):
        """Start the client"""
        receive_thread = threading.Thread(target=self.receive)
        receive_thread.start()
        
        write_thread = threading.Thread(target=self.write)
        write_thread.start()

if __name__ == "__main__":
    nickname = input("Choose your nickname before connecting: ")
    client = ChatClient()
    client.start()