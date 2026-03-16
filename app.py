import base64
import io
import mimetypes
import os

from flask import Flask, jsonify, render_template, request
from PIL import Image
from google import genai
from google.genai import types


app = Flask(__name__)

SUPPORTED_MODELS = {
    "gemini-2.5-pro": "Gemini 3 Pro 风格（映射 gemini-2.5-pro，高质量）",
    "gemini-2.5-flash-image-preview": "Gemini 3.1 Flash 风格（映射 gemini-2.5-flash-image-preview，更快）",
}
TARGET_SIZES = {
    "4k": (3840, 2160),
    "8k": (7680, 4320),
    "12k": (11520, 6480),
}


def _guess_mime(filename: str) -> str:
    mime, _ = mimetypes.guess_type(filename)
    return mime or "image/png"


def _force_canvas_size(image_bytes: bytes, target_size: tuple[int, int]) -> bytes:
    """Resize with LANCZOS to guarantee exact target canvas after model output."""
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    result = image.resize(target_size, Image.Resampling.LANCZOS)
    output = io.BytesIO()
    result.save(output, format="PNG", optimize=True)
    return output.getvalue()


def _extract_image_bytes(response) -> bytes | None:
    if not getattr(response, "candidates", None):
        return None
    for candidate in response.candidates:
        content = getattr(candidate, "content", None)
        if not content:
            continue
        for part in getattr(content, "parts", []) or []:
            inline_data = getattr(part, "inline_data", None)
            if inline_data and getattr(inline_data, "data", None):
                return inline_data.data
    return None


def upscale_with_gemini(
    image_bytes: bytes,
    mime_type: str,
    model: str,
    target_label: str,
) -> bytes:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("缺少 GEMINI_API_KEY 环境变量")

    if model not in SUPPORTED_MODELS:
        raise ValueError("不支持的模型")
    if target_label not in TARGET_SIZES:
        raise ValueError("不支持的分辨率")

    target_size = TARGET_SIZES[target_label]
    prompt = (
        "You are a professional image restoration and super-resolution system. "
        "Upscale this image to very high detail while preserving original composition, "
        "objects, identity, geometry, and colors. Do NOT add or remove content. "
        "Fix noise, compression artifacts, blur, and scratches naturally. "
        f"Target output canvas: {target_size[0]}x{target_size[1]} pixels. "
        "Return only one enhanced image."
    )

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents=[
            prompt,
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
        ],
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            temperature=0.1,
        ),
    )

    model_image = _extract_image_bytes(response)
    if not model_image:
        raise RuntimeError("模型没有返回图像结果，请重试或更换模型")

    # Ensure exact requested size for delivery.
    return _force_canvas_size(model_image, target_size)


@app.route("/")
def index():
    return render_template("index.html", models=SUPPORTED_MODELS)


@app.route("/api/upscale", methods=["POST"])
def api_upscale():
    if "image" not in request.files:
        return jsonify({"error": "请上传图片文件"}), 400

    image_file = request.files["image"]
    model = request.form.get("model", "gemini-2.5-pro")
    target = request.form.get("target", "4k")

    if image_file.filename == "":
        return jsonify({"error": "图片文件名为空"}), 400

    mime_type = _guess_mime(image_file.filename)
    image_bytes = image_file.read()
    if not image_bytes:
        return jsonify({"error": "读取图片失败"}), 400

    try:
        result = upscale_with_gemini(
            image_bytes=image_bytes,
            mime_type=mime_type,
            model=model,
            target_label=target,
        )
    except Exception as exc:  # Return readable errors for UI
        return jsonify({"error": str(exc)}), 500

    encoded = base64.b64encode(result).decode("utf-8")
    return jsonify(
        {
            "image_base64": encoded,
            "mime_type": "image/png",
            "target": target,
        }
    )


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=True)
