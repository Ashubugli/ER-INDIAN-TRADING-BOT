"""Render the Telegram signal card."""
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont


def _font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def create_signal_card(signal):
    label = str(signal).upper()
    if label not in {"LONG", "SHORT", "WAIT"}:
        label = "WAIT"
    image = Image.new("RGB", (1200, 680), "#10131b")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((34, 34, 1166, 646), radius=42, outline="#e53935", width=5)
    draw.rounded_rectangle((78, 78, 1122, 602), radius=34, fill="#191e2a")
    draw.text((120, 125), "ER INDIAN", fill="#ffffff", font=_font(48))
    draw.text((120, 205), "BINANCE FUTURES | BTCUSDT | 15M", fill="#aeb7c8", font=_font(27))
    draw.rounded_rectangle((120, 285, 1080, 505), radius=30, fill="#2a1720", outline="#ff3030", width=5)
    font = _font(112)
    bbox = draw.textbbox((0, 0), label, font=font)
    x = (1200 - (bbox[2] - bbox[0])) // 2
    draw.text((x, 325), label, fill="#ff3434", font=font, stroke_width=1, stroke_fill="#ff7777")
    draw.text((120, 545), "SIGNAL ONLY  |  NO AUTO ORDERS", fill="#c8ced9", font=_font(24))
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    output.seek(0)
    return output
