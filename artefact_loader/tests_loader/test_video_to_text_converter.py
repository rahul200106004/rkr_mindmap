import pytest
import os
from unittest.mock import patch, MagicMock, AsyncMock, call
from converters.video_to_text_converter import VideoToTextConverter

# Positive Test
@pytest.mark.asyncio
@patch('converters.video_to_text_converter.VideoFileClip')
@patch('converters.video_to_text_converter.AudioSegment')
@patch('converters.video_to_text_converter.speechsdk.SpeechRecognizer')
@patch('converters.video_to_text_converter.speechsdk.SpeechConfig')
@patch('converters.video_to_text_converter.speechsdk.audio.AudioConfig')
@patch('converters.video_to_text_converter.os.path.exists', return_value=True)
@patch('converters.video_to_text_converter.os.remove')
async def test_convert_video_file_success(mock_remove, mock_path_exists, mock_audio_config, mock_speech_config, mock_speech_recognizer, mock_audio_segment, mock_video_file_clip):
    # Setup mocks
    mock_video_instance = mock_video_file_clip.return_value
    mock_audio = MagicMock()
    mock_video_instance.audio = mock_audio
    mock_audio.write_audiofile = MagicMock()

    mock_audio_segment_instance = mock_audio_segment.from_file.return_value
    mock_audio_segment_instance.set_channels.return_value = mock_audio_segment_instance
    mock_audio_segment_instance.set_frame_rate.return_value = mock_audio_segment_instance
    mock_audio_segment_instance.apply_gain.return_value = mock_audio_segment_instance
    mock_audio_segment_instance.export = MagicMock()

    mock_speech_recognizer_instance = mock_speech_recognizer.return_value
    mock_speech_recognizer_instance.recognized.connect = MagicMock()
    mock_speech_recognizer_instance.session_stopped.connect = MagicMock()
    mock_speech_recognizer_instance.canceled.connect = MagicMock()
    mock_speech_recognizer_instance.start_continuous_recognition = MagicMock()
    mock_speech_recognizer_instance.stop_continuous_recognition = MagicMock()

    converter = VideoToTextConverter()

    # Patch threading.Event to simulate done event
    with patch('converters.video_to_text_converter.threading.Event') as mock_event:
        mock_done = MagicMock()
        mock_event.return_value = mock_done
        mock_done.wait = MagicMock()
        mock_done.set = MagicMock()

        result = await converter.convert("test.mp4")

    mock_video_file_clip.assert_called_once_with("test.mp4")
    mock_audio.write_audiofile.assert_called_once()
    mock_audio_segment.from_file.assert_called_once()
    mock_audio_segment_instance.export.assert_called_once()
    mock_speech_recognizer.assert_called_once()
    mock_done.wait.assert_called_once()
    mock_speech_recognizer_instance.start_continuous_recognition.assert_called_once()
    mock_speech_recognizer_instance.stop_continuous_recognition.assert_called_once()
    mock_remove.assert_any_call("test_temp.wav")
    mock_remove.assert_any_call("test.wav")
    assert isinstance(result, str)

# Boundary Test
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from converters.video_to_text_converter import VideoToTextConverter


@pytest.mark.asyncio
async def test_convert_unsupported_file_format():
    converter = VideoToTextConverter()
    result = await converter.convert("file.unsupported")
    assert result == ""

# Negative Test
@pytest.mark.asyncio
@patch('converters.video_to_text_converter.os.path.exists', return_value=True)
@patch('converters.video_to_text_converter.os.remove')
async def test_convert_exception_handling(mock_remove, mock_path_exists):
    converter = VideoToTextConverter()

    # Patch VideoFileClip to raise exception
    with patch('converters.video_to_text_converter.VideoFileClip', side_effect=Exception("error")):
        result = await converter.convert("test.mp4")
        assert result == ""
        mock_remove.assert_any_call("test_temp.wav")
        mock_remove.assert_any_call("test.wav")
