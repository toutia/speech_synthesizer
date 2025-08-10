# Speech Synthesizer

**speech_synthesizer** is a Python-based application designed for text-to-speech (TTS) synthesis. It integrates with the Triton Inference Server for TTS models and ROS (Robot Operating System) for message publishing. The application can be configured and managed as a systemd service for continuous operation.

## Features

- Text-to-speech synthesis using Triton Inference Server and xttsv2.
- ROS integration for message publishing.
- Configurable audio output settings.
- Systemd service setup for automatic startup.

## Requirements

- Python 3.6 or higher
- Triton Inference Server
- ROS (for ROS integration)
- PyAudio (for audio playback)

