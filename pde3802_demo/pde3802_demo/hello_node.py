import rclpy
from rclpy.node import Node
from std_msgs.msg import String
 
 
class HelloNode(Node):
    def __init__(self):
        super().__init__('hello_node')
        self.pub = self.create_publisher(String, 'pde3802_hello', 10)
        self.count = 0
        self.create_timer(1.0, self.tick)      # call tick() every 1 s
 
    def tick(self):
        msg = String()
        msg.data = f'Hello from group 06, message {self.count}'
        self.pub.publish(msg)
        self.get_logger().info(msg.data)
        self.count += 1
 
 
def main():
    rclpy.init()
    node = HelloNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    node.destroy_node()
    rclpy.try_shutdown()
 
 
if __name__ == '__main__':
    main()
