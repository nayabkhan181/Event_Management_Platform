import io
import random
import string

from PIL import Image, ImageDraw, ImageFont

CAPTCHA_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
CAPTCHA_SESSION_KEY = 'captcha_code'


def generate_captcha_code(length: int = 6) -> str:
    return ''.join(random.choices(CAPTCHA_CHARS, k=length))


def _get_font(size: int = 32):
    for font_name in ('arialbd.ttf', 'arial.ttf', 'DejaVuSans-Bold.ttf', 'segoeui.ttf'):
        try:
            return ImageFont.truetype(font_name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render_captcha_image(code: str) -> bytes:
    width, height = 210, 64
    image = Image.new('RGB', (width, height), (244, 246, 255))
    draw = ImageDraw.Draw(image)

    # Background noise lines
    for _ in range(7):
        x1, y1 = random.randint(0, width), random.randint(0, height)
        x2, y2 = random.randint(0, width), random.randint(0, height)
        color = (
            random.randint(150, 210),
            random.randint(150, 210),
            random.randint(190, 235),
        )
        draw.line([(x1, y1), (x2, y2)], fill=color, width=2)

    # Background noise dots
    for _ in range(90):
        x, y = random.randint(0, width - 1), random.randint(0, height - 1)
        color = (
            random.randint(130, 200),
            random.randint(130, 200),
            random.randint(170, 230),
        )
        draw.point((x, y), fill=color)

    font = _get_font(32)
    char_spacing = (width - 28) // len(code)

    for idx, char in enumerate(code):
        char_img = Image.new('RGBA', (42, 52), (255, 255, 255, 0))
        char_draw = ImageDraw.Draw(char_img)
        text_color = (
            random.randint(30, 90),
            random.randint(30, 85),
            random.randint(130, 210),
        )
        char_draw.text((8, 6), char, font=font, fill=text_color)
        rotated = char_img.rotate(random.randint(-18, 18), expand=1)
        x_pos = 12 + idx * char_spacing + random.randint(-2, 3)
        y_pos = random.randint(4, 12)
        image.paste(rotated, (x_pos, y_pos), rotated)

    buffer = io.BytesIO()
    image.save(buffer, format='PNG')
    return buffer.getvalue()


def set_session_captcha(request) -> str:
    code = generate_captcha_code()
    request.session[CAPTCHA_SESSION_KEY] = code
    request.session.modified = True
    return code


def verify_session_captcha(request, user_input: str) -> bool:
    expected = request.session.pop(CAPTCHA_SESSION_KEY, None)
    if not expected or not user_input:
        return False
    return user_input.strip().upper() == expected.strip().upper()
