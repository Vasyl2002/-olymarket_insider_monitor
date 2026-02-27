## Polymarket Insider Monitor

Python‑скрипт, который:
- **пуллит свежие трейды** с Polymarket Data API (`/trades`);
- **фильтрует аномальные/подозрительные ставки** (новые кошельки, крупные ставки и т.п.);
- шлёт **детальные алерты в Telegram**.

> Важно: это **не детектор “инсайда” как факта**, а аналитический инструмент, показывающий нетипичное поведение.

---

### 1. Установка

```bash
cd polymarket_insider_monitor
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

---

### 2. Конфиг

Создай `.env` в корне `polymarket_insider_monitor`:

```bash
TELEGRAM_BOT_TOKEN=123456:ABC...        # токен бота
TELEGRAM_CHAT_ID=123456789              # chat_id или id канала

# Необязательно, есть значения по умолчанию
POLL_INTERVAL_SECONDS=10                # как часто опрашивать /trades
MIN_BIG_TRADE_SIZE=1000                 # порог крупной ставки (в USDC.e)
NEW_ADDRESS_MAX_PREVIOUS_TRADES=3       # до скольки прошлых трейдов считаем адрес «новым»
MIN_SCORE_TO_ALERT=60                   # минимальный скор для алерта
```

Telegram:
- создай бота через `@BotFather`, возьми `TELEGRAM_BOT_TOKEN`;
- добавь бота в свой чат/канал, дай ему право писать;
- получи `TELEGRAM_CHAT_ID` (через любой бот типа `@userinfobot` или выводом логов из скрипта).

---

### 3. Как это работает (MVP)

- Скрипт ходит в **`https://data-api.polymarket.com/trades`** без авторизации.
- Хранит трейды в локальной **SQLite** (`polymarket_insider.db`).
- Для каждого нового трейда:
  - считает **историю адреса** (кол-во трейдов, объём и т.п.);
  - даёт простой **скор “подозрительности”** на основе эвристик:
    - новый адрес + крупная ставка;
    - адрес уже делал несколько крупных ставок ранее и снова агрессивно заходит;
  - если скор ≥ `MIN_SCORE_TO_ALERT` — отправляет **Telegram‑алерт**.

В алерте показывается:
- адрес кошелька;
- название/slug события;
- сторона и цена/коэфф;
- размер ставки;
- сколько у адреса уже трейдов в базе;
- **процент успешных ставок**: пока поле закладка под будущее (на уровне кода предусмотрено, но логику подтягивания резолвов можно дописать отдельно).

---

### 4. Запуск

```bash
.venv\Scripts\activate
python main.py
```

Скрипт будет крутиться в цикле, периодически опрашивать API и слать алерты в Telegram.

Остановить — `Ctrl+C`.

---

### 5. Деплой на VPS (рядом с Binance Scanner)

Софт **не конфликтует** со сканером: не слушает порты, ходит только в API Polymarket, отдельная папка и свой venv. На одном VPS (4 vCPU, 8 GB RAM) оба спокойно крутятся.

#### Вариант через GitHub (проще всего)

1. **Локально:** залей проект в репозиторий (отдельный репо или папка `polymarket_insider_monitor` в общем с бинанс-сканером). Файл `.gitignore` уже исключает `.env`, `.venv`, `*.db` — секреты в репо не попадут.

2. **На сервере (Ubuntu):**
   ```bash
   cd /home/YOUR_USER
   git clone https://github.com/YOUR_USER/polymarket_insider_monitor.git
   cd polymarket_insider_monitor
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. **Создать `.env`** на сервере (в репо его нет):
   ```bash
   nano .env
   # вставить TELEGRAM_BOT_TOKEN=..., TELEGRAM_CHAT_ID=..., и т.д.
   ```

4. Дальше — systemd или screen (см. ниже). При обновлениях кода на сервере достаточно:
   ```bash
   cd /home/YOUR_USER/polymarket_insider_monitor && git pull
   sudo systemctl restart polymarket-insider   # если через systemd
   ```

#### Вариант без GitHub (копирование папки)

1. **С ПК на VPS:** `scp -r polymarket_insider_monitor user@57.128.239.45:/home/user/`
2. **На сервере:** те же шаги — зайти в папку, `python3 -m venv .venv`, `pip install -r requirements.txt`, создать `.env`.

#### Запуск (общее для обоих вариантов)

**Запуск вместе со сканером** — два варианта.

   **Вариант A: systemd (рекомендуется)**  
   Создай юнит для Polymarket (сканер оставь как уже настроен):

   ```bash
   sudo nano /etc/systemd/system/polymarket-insider.service
   ```

   Содержимое (подставь свой путь и пользователя):

   ```ini
   [Unit]
   Description=Polymarket Insider Monitor
   After=network.target

   [Service]
   Type=simple
   User=YOUR_USER
   WorkingDirectory=/home/YOUR_USER/polymarket_insider_monitor
   ExecStart=/home/YOUR_USER/polymarket_insider_monitor/.venv/bin/python main.py
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

   Затем:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable polymarket-insider
   sudo systemctl start polymarket-insider
   sudo systemctl status polymarket-insider
   ```

   Логи: `journalctl -u polymarket-insider -f`

   **Вариант B: screen/tmux**  
   Сканер в одной сессии, Polymarket в другой:
   ```bash
   screen -S polymarket
   cd /home/user/polymarket_insider_monitor && source .venv/bin/activate && python main.py
   # Ctrl+A, D — отцепиться; screen -r polymarket — вернуться
   ```

Итог: сканер и Polymarket монитор — два независимых процесса, общая машина, друг другу не мешают.

---

### 6. Что можно улучшить дальше

- Реальная статистика **win‑rate** по уже резолвленным маркетам (через gamma/data API + разметка сделок).
- Более сложные паттерны:
  - ставки против “толпы” (через order book / midpoint price);
  - кластеризация похожих адресов.
- Веб‑панель для просмотра истории алертов и адресов.

