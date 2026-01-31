# 🐳 Docker Cleaner

Jednoduchý CLI nástroj pro vyčištění lokálního Docker prostředí. Pomůže vám uvolnit místo na disku odstraněním nepotřebných Docker zdrojů.

## ✨ Funkce

- 📊 Přehledné zobrazení, kolik místa zabírají:
  - Dangling images (nepoužívané vrstvy)
  - Zastavené kontejnery
  - Nepoužívané volumes
  - Build cache
- 🧹 Interaktivní menu pro výběr, co chcete smazat
- 🎨 Barevný výstup v terminálu
- ⚡ Možnost smazat vše najednou

## 📋 Požadavky

- Python 3.8+
- Docker (běžící Docker daemon)
- Přístup k Docker socketu

## 🚀 Instalace

1. Naklonujte repozitář:
```bash
git clone https://github.com/your-username/docker-cleaner.git
cd docker-cleaner
```

2. Vytvořte virtuální prostředí (doporučeno):
```bash
python3 -m venv venv
source venv/bin/activate  # Linux/macOS
# nebo
venv\Scripts\activate     # Windows
```

3. Nainstalujte závislosti:
```bash
pip install -r requirements.txt
```

## 💻 Použití

Spusťte skript:
```bash
python docker_cleaner.py
```

### Režimy čištění

1. **Interaktivní režim** - Pro každou kategorii (images, kontejnery, volumes, cache) se vás zeptá, zda ji chcete vyčistit
2. **Smazat vše** - Smaže všechny nepotřebné zdroje najednou
3. **Ukončit** - Zobrazí pouze přehled bez mazání

## 📸 Ukázka výstupu

```
╭──────────────────────────────────────────╮
│ 🐳 Docker Cleaner                        │
│ Nástroj pro vyčištění Docker prostředí   │
╰──────────────────────────────────────────╯

        📊 Přehled Docker prostředí
╭────────────────────────┬───────┬──────────┬──────────────╮
│ Kategorie              │ Počet │ Velikost │ Stav         │
├────────────────────────┼───────┼──────────┼──────────────┤
│ 🖼️  Dangling Images    │ 5     │ 1.23 GB  │ ⚠ K vyčištění│
│ 📦 Zastavené kontejnery│ 3     │ 256 MB   │ ⚠ K vyčištění│
│ 💾 Nepoužívané volumes │ 2     │ 512 MB   │ ⚠ K vyčištění│
│ 🔧 Build cache         │ -     │ 2.00 GB  │ 📁 Cache     │
├────────────────────────┼───────┼──────────┼──────────────┤
│ 📈 CELKEM              │       │ 3.99 GB  │              │
╰────────────────────────┴───────┴──────────┴──────────────╯
```

## ⚠️ Varování

- **Zastavené kontejnery** - Před smazáním se ujistěte, že nepotřebujete jejich logy nebo data
- **Volumes** - Smazání volumes je nevratné! Data budou ztracena
- **Build cache** - Smazání cache může zpomalit příští buildy

## 🤝 Přispívání

Příspěvky jsou vítány! Neváhejte otevřít issue nebo pull request.

## 📄 Licence

MIT License - viz [LICENSE](LICENSE) soubor pro detaily.

## 🙏 Poděkování

- [docker-py](https://github.com/docker/docker-py) - Python SDK pro Docker
- [rich](https://github.com/Textualize/rich) - Krásné formátování v terminálu
