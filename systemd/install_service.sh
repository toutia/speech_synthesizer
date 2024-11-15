# Copy the service file to the systemd directory for custom services
sudo cp speech_synthesizer.service /etc/systemd/system/speech_synthesizer.service

# Reload the systemd manager configuration to recognize the new service file
sudo systemctl daemon-reload

# Start the speech_synthesizer service immediately
sudo systemctl start speech_synthesizer.service

# Enable the service to start automatically at boot
sudo systemctl enable speech_synthesizer.service

# Check the current status of the speech_synthesizer service to ensure it’s running correctly
sudo systemctl status speech_synthesizer.service

# View real-time logs for the speech_synthesizer service
journalctl -u speech_synthesizer.service -f
