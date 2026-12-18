from PIL import Image, ImageDraw as Draw

card = Image.new('RGB', (400, 200), 'white')
Draw.Draw(card).text((30, 50), 'Revenue: $100', fill='black')
