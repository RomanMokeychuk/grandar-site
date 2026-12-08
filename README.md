# grandar-site

Новий сайт GRANDAR. Одна сторінка без збірки й бібліотек.

- `index.html` — розмітка, стилі та скрипти
- `img/` — фото для блоку послуг
- `films/` — п'ять роликів, які перемотує скрол (`sea`, `port`, `customs`, `road`, `warehouse`), і перший кадр кожного у `.jpg`

## Як замінити ролик

Ролик має бути 16:9, без звуку, з частими ключовими кадрами, інакше скрол смикатиметься:

```
ffmpeg -i new.mp4 -an -c:v libx264 -crf 26 -g 4 -keyint_min 4 -sc_threshold 0 -bf 0 -refs 1 -pix_fmt yuv420p -movflags +faststart films/road.mp4
ffmpeg -i films/road.mp4 -frames:v 1 -q:v 4 films/road.jpg
```

## Перед запуском на grandarltd.com

- прибрати `<meta name="robots" content="noindex">` з `index.html`
- перевірити email у контактах
- підключити відправку заявок
