
import os
import cv2
import torch
import numpy as np

from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel


MODEL_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "models",
    "Epoch_1"
)

BASE_MODEL = "microsoft/trocr-base-handwritten"

processor = None
model = None


def load_ocr_model():
    global processor, model

    print("Loading TrOCR Processor...")
    processor = TrOCRProcessor.from_pretrained(BASE_MODEL)

    print("Loading Dataset 2 Fine-tuned Model...")
    model = VisionEncoderDecoderModel.from_pretrained(MODEL_PATH)

    model.eval()

    print("TrOCR Model Loaded Successfully!")

    return processor, model


def square_crop_image(image):

    image = image.convert("RGB")
    img_array = np.array(image)

    gray = cv2.cvtColor(
        img_array,
        cv2.COLOR_RGB2GRAY
    )

    mask = (gray < 245).astype("uint8")

    count, labels, stats, _ = cv2.connectedComponentsWithStats(
        mask,
        connectivity=8
    )

    valid = np.zeros_like(mask)

    for i in range(1, count):

        if stats[i, cv2.CC_STAT_AREA] >= 5:
            valid[labels == i] = 1

    ys, xs = np.where(valid > 0)

    if len(xs) == 0:
        return image

    x1, x2 = xs.min(), xs.max()
    y1, y2 = ys.min(), ys.max()

    pad = max(
        10,
        int(0.08 * max(x2 - x1 + 1, y2 - y1 + 1))
    )

    x1 = max(0, x1 - pad)
    y1 = max(0, y1 - pad)

    x2 = min(img_array.shape[1], x2 + pad + 1)
    y2 = min(img_array.shape[0], y2 + pad + 1)

    cropped = img_array[y1:y2, x1:x2]

    h, w = cropped.shape[:2]

    scale = 340 / max(h, w)

    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))

    resized = cv2.resize(
        cropped,
        (new_w, new_h),
        interpolation=(
            cv2.INTER_AREA if scale < 1
            else cv2.INTER_CUBIC
        )
    )

    square = np.ones(
        (384, 384, 3),
        dtype=np.uint8
    ) * 255

    x_offset = (384 - new_w) // 2
    y_offset = (384 - new_h) // 2

    square[
        y_offset:y_offset + new_h,
        x_offset:x_offset + new_w
    ] = resized

    return Image.fromarray(square)


def predict_text(image):

    if processor is None or model is None:
        load_ocr_model()

    # Apply selected square-cropping preprocessing
    processed_image = square_crop_image(image)

    device = next(model.parameters()).device

    pixel_values = processor(
        images=processed_image,
        return_tensors="pt"
    ).pixel_values.to(device)

    with torch.no_grad():

        outputs = model.generate(
            pixel_values,
            max_new_tokens=10,
            return_dict_in_generate=True,
            output_scores=True
        )

    predicted_text = processor.batch_decode(
        outputs.sequences,
        skip_special_tokens=True
    )[0].strip()

    token_scores = outputs.scores

    if len(token_scores) > 0:

        probabilities = [
            torch.softmax(score, dim=-1).max(dim=-1).values
            for score in token_scores
        ]

        confidence = (
            torch.stack(probabilities).mean().item() * 100
        )

    else:
        confidence = 0.0

    return predicted_text, round(confidence, 2)
