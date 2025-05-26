# Copyright 2020-2021, NVIDIA CORPORATION & AFFILIATES. All rights reserved.
#
# Redistribution and use in source and binary forms, with or without
# modification, are permitted provided that the following conditions
# are met:
#  * Redistributions of source code must retain the above copyright
#    notice, this list of conditions and the following disclaimer.
#  * Redistributions in binary form must reproduce the above copyright
#    notice, this list of conditions and the following disclaimer in the
#    documentation and/or other materials provided with the distribution.
#  * Neither the name of NVIDIA CORPORATION nor the names of its
#    contributors may be used to endorse or promote products derived
#    from this software without specific prior written permission.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS ``AS IS'' AND ANY
# EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
# PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE COPYRIGHT OWNER OR
# CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL,
# EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO,
# PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR
# PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY
# OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

import sys

import numpy as np
import tritonclient.http as httpclient
import tritonclient.grpc as grpcclient
from tritonclient.utils import *
import sounddevice as sd

model_name = "xtts"


def callback(result, error):
    if error:
        print("Error:", error)
    else:
        print("Result:", result)
        audio_chunk = result.as_numpy("audio")
        sd.play(audio_chunk, 24000, blocking=False)
        sd.wait()


with grpcclient.InferenceServerClient(
    url="localhost:8001", verbose=True
) as triton_client:

    triton_client.start_stream(callback=callback)

    text = "hello what is this experience "
    text_array = np.array([text], dtype=np.object_)
    language = "en"
    language_array = np.array([language], dtype=np.object_)

    inputs = [
        grpcclient.InferInput(
            "text", text_array.shape, np_to_triton_dtype(text_array.dtype)
        ),
        # grpcclient.InferInput(
        #     "speaker_embedding",
        #     speaker_embedding.shape,
        #     np_to_triton_dtype(speaker_embedding.dtype),
        # ),
        grpcclient.InferInput(
            "language", language_array.shape, np_to_triton_dtype(language_array.dtype)
        ),
    ]

    inputs[0].set_data_from_numpy(text_array)
    # inputs[1].set_data_from_numpy(speaker_embedding)
    inputs[1].set_data_from_numpy(language_array)

    outputs = [
        grpcclient.InferRequestedOutput("audio"),
    ]
    # print("sending")
    # result = client.infer(model_name, inputs, request_id=str(1), outputs=outputs)
    # print("got result ")

    # audio_output = result.as_numpy("audio")

    # sd.play(audio_output, 24000)
    # sd.wait()
    # sys.exit(0)

    triton_client.async_stream_infer(
        model_name="xtts",
        inputs=inputs,
        request_id="0",
        outputs=outputs,
    )
