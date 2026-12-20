from PIL import Image, ImageDraw
import os

def draw_mic(draw, scale=1.0):
    # Жёлтый микрофон с чёрной обводкой, занимает почти всю иконку
    s = lambda v: v * scale
    # Капсула
    draw.rounded_rectangle([s(96), s(40), s(160), s(150)], radius=s(32),
                           fill=(255, 215, 0, 255), outline=(20, 20, 20, 255), width=int(s(6)))
    # Решётка на капсуле
    for y in range(60, 140, 16):
        draw.line([s(108), s(y), s(148), s(y)], fill=(20, 20, 20, 255), width=int(s(3)))
    # Дуга-держатель
    draw.arc([s(70), s(95), s(186), s(200)], start=0, end=180,
             fill=(20, 20, 20, 255), width=int(s(10)))
    draw.arc([s(70), s(95), s(186), s(200)], start=0, end=180,
             fill=(255, 215, 0, 255), width=int(s(6)))
    # Ножка
    draw.rectangle([s(120), s(196), s(136), s(226)],
                   fill=(255, 215, 0, 255), outline=(20, 20, 20, 255), width=int(s(4)))
    # Основание
    draw.rounded_rectangle([s(92), s(222), s(164), s(238)], radius=s(6),
                           fill=(255, 215, 0, 255), outline=(20, 20, 20, 255), width=int(s(4)))

img = Image.new('RGBA', (256, 256), (0, 0, 0, 0))  # прозрачный фон
draw = ImageDraw.Draw(img)
draw_mic(draw, 1.0)

out = os.path.dirname(os.path.abspath(__file__))
img.save(os.path.join(out, "mic_icon.png"), 'PNG')
img.save(os.path.join(out, "mic_icon.ico"), format='ICO',
         sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
print("Готово:", os.path.join(out, "mic_icon.ico"))