from utilities.schemas import ImageToTextResponse

def test_image_to_text_response_model():
    response = ImageToTextResponse(image_text="Sample text")
    assert response.image_text == "Sample text"
    # Test default value
    response_default = ImageToTextResponse()
    assert response_default.image_text is None
