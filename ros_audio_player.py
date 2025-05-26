import rclpy
from rclpy.node import Node
from std_msgs.msg import UInt8MultiArray
from std_srvs.srv import Trigger

import queue
import numpy as np
import time
import gi

gi.require_version("Gst", "1.0")
from gi.repository import Gst, GLib

import threading

"""
./riva_start.sh


python ros_speech_synthesizer.py

python ros_audio_player.py


ros2 topic pub /transcripts std_msgs/String "data: 'ceci est possible parce que il faut aller dans les détails '"  --once




"""


# Audio config
SAMPLE_RATE = 24000
CHANNELS = 1
CHUNK_DURATION_SEC = 0.5  # How long each chunk is, in seconds
CHUNK_SIZE = int(SAMPLE_RATE * CHUNK_DURATION_SEC)  # samples per chunk

# Create silence chunk (float32 zeros)
silence_chunk = np.zeros(CHUNK_SIZE, dtype=np.float32).tobytes()

# Thread-safe queue for audio chunks
audio_queue = queue.Queue()


class AudioPlayerNode(Node):
    def __init__(self):
        super().__init__("audio_player_node")
        self.srv = self.create_service(
            Trigger, "get_audio_playback_status", self.handle_playback_status
        )
        # Subscribe to /audio topic
        self.subscription = self.create_subscription(
            UInt8MultiArray, "audio", self.audio_callback, 20
        )

        # Initialize GStreamer
        Gst.init(None)
        self.pipeline, self.appsrc = self.setup_gstreamer_pipeline()

        self.pipeline.set_state(Gst.State.PLAYING)

        # Start push thread
        push_thread = threading.Thread(
            target=self.gstreamer_push_loop, args=(), daemon=True
        )
        push_thread.start()

        self.get_logger().info("AudioPlayerNode is ready and listening on /audio")
        self.is_playing = False

    def setup_gstreamer_pipeline(self):
        pipeline = Gst.parse_launch(
            "appsrc name=appsrc ! audioconvert ! audioresample ! queue ! pulsesink"
        )
        appsrc = pipeline.get_by_name("appsrc")
        appsrc.set_property("format", Gst.Format.TIME)
        appsrc.set_property("is-live", True)
        appsrc.set_property("block", True)
        # appsrc.set_property("do-timestamp", True)
        appsrc.set_property(
            "caps",
            Gst.Caps.from_string(
                "audio/x-raw,format=F32LE,channels=1,rate=24000 ,layout=interleaved"
            ),
        )

        return pipeline, appsrc

    def gstreamer_push_loop(self):
        """
        Push audio chunks or silence to GStreamer appsrc at fixed intervals.
        """

        timestamp = 0

        while True:
            audio_data = None
            # sleep_duration = 1000000000
            try:
                # Try get audio chunk non-blocking
                audio_data = audio_queue.get_nowait()
                # sleep_duration = Gst.SECOND * (len(audio_data) / (4 * 24000))
                # print("Pushing real audio chunk")
                self.is_playing = True

            except queue.Empty:
                # No chunk available → push silence
                audio_data = silence_chunk
                # print("Pushing silence chunk")

            buffer = Gst.Buffer.new_allocate(None, len(audio_data), None)
            buffer.fill(0, audio_data)
            duration = Gst.SECOND * (len(audio_data) / (4 * 24000))
            print("Audio duration : ", duration)
            buffer.duration = int(duration)
            # buffer.pts = timestamp
            # buffer.dts = timestamp

            ret = self.appsrc.emit("push-buffer", buffer)
            if ret != Gst.FlowReturn.OK:
                print(f"Buffer push failed: {ret}")
                break

            timestamp += duration
            # accounting for op time

            # duration = duration - 100000000
            # Sleep exactly chunk duration before pushing next chunk
            time.sleep(duration / 1e9)
            self.is_playing = False

    def audio_callback(self, msg):

        print("recieved audio")
        audio_data = bytes(msg.data)  # Ensure we get raw bytes

        audio_queue.put(audio_data)

    def handle_playback_status(self, request, response):
        response.success = self.is_playing
        response.message = "Audio is playing" if self.is_playing else "Audio is stopped"
        return response


def main(args=None):
    rclpy.init(args=args)
    node = AudioPlayerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Shutting down AudioPlayerNode")
    finally:
        node.pipeline.set_state(Gst.State.NULL)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
