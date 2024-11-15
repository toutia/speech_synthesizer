#!/bin/bash

# Define ports and log files (optional)

SPEECH_SYNTHESIZER_LOG="speech_synthesizer.log"


VENV_PATH="/home/touti/dev/speech_synthesizer/.venv_ss"


echo "activating the virtual environment..."
source  "$VENV_PATH/bin/activate"
# Start the Rasa server
echo "Starting the speech synthesizer ..."
python speech_synthesizer.py > $SPEECH_SYNTHESIZER_LOG 2>&1 &



trap "deactivate" EXIT