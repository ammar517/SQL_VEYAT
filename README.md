# SQL VEYAT v1.600.0

![screenshot](screenshot.jpg)

## Kurulum

### Termux (Android)

```bash
pkg update && pkg upgrade -y
pkg install python git wget curl libjpeg-turbo zlib -y

git clone https://github.com/ammar517/SQL_VEYAT.git
cd SQL_VEYAT

pip install -r requirements.txt

cp .env.example .env
nano .env
# ADMIN_SIFRE=senin_sifren

python3 SQL_VEYAT.py
```

### Linux / VDS

```bash
sudo apt update && sudo apt install -y python3 python3-pip git curl

cd ~/SQL_VEYAT
pip3 install -r requirements.txt

cp .env.example .env && nano .env

python3 SQL_VEYAT.py
```

---

## Destek

- **Telegram:** [t.me/+CCJ6lpyYEgkxYmRk](https://t.me/+CCJ6lpyYEgkxYmRk)
- **E-posta:** [sql.veyat@gmail.com](mailto:sql.veyat@gmail.com)
- **Geliştirici:** @BY_SADRAZAM
