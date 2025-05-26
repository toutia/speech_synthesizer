import rclpy
from rclpy.node import Node
from std_msgs.msg import String
from std_msgs.msg import UInt8MultiArray
import numpy as np
import tritonclient.grpc as grpcclient
from tritonclient.utils import np_to_triton_dtype
from threading import Thread


class TTSClientNode(Node):
    def __init__(self):
        super().__init__("tts_triton_node")

        # ROS 2 Subscriber for transcript text
        self.subscription = self.create_subscription(
            String, "/transcripts", self.transcript_callback, 10
        )

        # ROS 2 Publisher for generated audio
        self.audio_pub = self.create_publisher(UInt8MultiArray, "/audio", 20)

        # Start Triton client and stream
        self.triton_client = grpcclient.InferenceServerClient(
            url="localhost:8001", verbose=False
        )
        self.triton_client.start_stream(callback=self.triton_callback)

        self.get_logger().info("TTSClientNode initialized. Waiting for transcripts...")

    def transcript_callback(self, msg: String):
        language_code, text = msg.data.split(":")
        text = text.strip()
        if not text:
            return

        self.get_logger().info(f"Received transcript: {text}")

        # Prepare Triton input
        text_array = np.array([text], dtype=np.object_)
        language_array = np.array([language_code], dtype=np.object_)

        inputs = [
            grpcclient.InferInput(
                "text", text_array.shape, np_to_triton_dtype(text_array.dtype)
            ),
            grpcclient.InferInput(
                "language",
                language_array.shape,
                np_to_triton_dtype(language_array.dtype),
            ),
        ]

        inputs[0].set_data_from_numpy(text_array)
        inputs[1].set_data_from_numpy(language_array)

        outputs = [grpcclient.InferRequestedOutput("audio")]

        # Send async request to Triton
        self.triton_client.async_stream_infer(
            model_name="xtts",
            inputs=inputs,
            request_id="0",
            outputs=outputs,
        )

    def triton_callback(self, result, error):
        if error:
            self.get_logger().error(f"Triton error: {error}")
            return

        audio_chunk = result.as_numpy("audio")
        print(audio_chunk.shape, audio_chunk.dtype)
        duration = len(audio_chunk) / 24000  # if sample rate is 24kHz
        print(f"Chunk duration: {duration:.3f} sec")
        if audio_chunk is not None:
            # if audio_chunk.dtype == np.float32:
            #     audio_chunk = (audio_chunk * 32767).astype(np.int16)
            audio_bytes = audio_chunk.tobytes()
            msg = UInt8MultiArray()
            msg.data = list(audio_bytes)
            self.audio_pub.publish(msg)
            self.get_logger().info("Published audio chunk ")


def main(args=None):
    rclpy.init(args=args)
    node = TTSClientNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down TTSClientNode...")
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
