from openai import AsyncAzureOpenAI
from configuration import AZURE_SPEECH_KEY, AZURE_SPEECH_REGION
import base64, logging, threading, os
from moviepy import VideoFileClip
from pydub import AudioSegment
import azure.cognitiveservices.speech as speechsdk

SYSTEM_MESSAGE = """
Look at the image and understand the content of the image. Return a summary of the image in under 200 words.
If the image is not clear, return a message indicating that the image could not be processed.
"""


class VideoToTextConverter:
    """
    A class to convert Video content to a markdown format.
    """

    def __init__(self):
        self.speech_key = AZURE_SPEECH_KEY
        self.speech_region = AZURE_SPEECH_REGION

    async def convert(self, file_path_to_convert: str) -> str:
        video_description = ""
        raw_audio_path = file_path_to_convert.rsplit(".", 1)[0] + ".wav"
        temp_audio_path = file_path_to_convert.rsplit(".", 1)[0] + "_temp.wav"

        try:
            logging.info(f"converting video file: {file_path_to_convert} to text")
            # Check file extension
            file_extension = file_path_to_convert.split('.')[-1].lower()
            if file_extension in ['mp4', 'avi', 'mov','mkv', 'wmv']:
                # Step 1: Extract audio
                video = VideoFileClip(file_path_to_convert)
                video.audio.write_audiofile(raw_audio_path, logger=None)
            elif file_extension in ['mp3', 'wav']:
                # Step 1: Use audio file directly
                raw_audio_path = file_path_to_convert
            else:
                raise ValueError("Unsupported file format")
            
            # Step 2: Preprocess audio with pydub
            audio = AudioSegment.from_file(raw_audio_path)
            audio = audio.set_channels(1).set_frame_rate(16000).apply_gain(+5)
            audio.export(temp_audio_path, format="wav")

            # Step 3: Transcribe using Azure Speech SDK
            speech_config = speechsdk.SpeechConfig(
                subscription=self.speech_key, region=self.speech_region
            )
            audio_config = speechsdk.audio.AudioConfig(filename=temp_audio_path)
            recognizer = speechsdk.SpeechRecognizer(
                speech_config=speech_config, audio_config=audio_config
            )

            full_text = []
            done = threading.Event()

            def handle_result(evt):
                if evt.result.reason == speechsdk.ResultReason.RecognizedSpeech:
                    full_text.append(evt.result.text)

            def stop_cb(evt):
                logging.info("Recognition session stopped.")
                done.set()

            recognizer.recognized.connect(handle_result)
            recognizer.session_stopped.connect(stop_cb)
            recognizer.canceled.connect(stop_cb)

            recognizer.start_continuous_recognition()
            done.wait()
            recognizer.stop_continuous_recognition()

            video_description = " ".join(full_text)
        except Exception as e:
            logging.error("Video transcription failed", exc_info=e)
            video_description = ""
        finally:
            # Clean up temp files
            for path in [
                temp_audio_path,
                raw_audio_path,
            ]:
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except Exception as cleanup_err:
                        logging.warning(
                            f"Failed to remove temp file {path}: {cleanup_err}"
                        )

        return video_description.strip()
