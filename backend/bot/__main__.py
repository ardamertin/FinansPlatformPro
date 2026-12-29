"""Komutlar: python -m backend.bot [calistir | durdur | devam | durum]"""
from __future__ import annotations

import argparse
import json
import logging

from backend.bot.runner import BotConfig, SanalBot
from backend.services.portfolio_db import PortfolioError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m backend.bot", description="Sanal parayla kripto al-sat botu.")
    parser.add_argument("komut", nargs="?", default="calistir", choices=["calistir", "durdur", "devam", "durum"])
    command = parser.parse_args(argv).komut
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    bot = SanalBot(BotConfig.from_env())
    if command == "calistir":
        try:
            bot.run()
        except KeyboardInterrupt:
            print("Bot durduruldu.")
    elif command == "durdur":
        bot.portfolio.set_global_kill_switch(True)
        print("Acil durdurma AÇIK: yeni emir verilmez, açık pozisyonlar kapatılmaz (zarar-kes de çalışmaz).")
    elif command == "devam":
        bot.resume()
        print("Acil durdurma kapalı: bot emir verebilir.")
    else:
        bot.refresh_all()
        print(f"Acil durdurma: {'AÇIK' if bot.portfolio.global_kill_switch() else 'kapalı'}")
        try:
            print(json.dumps(bot.summary(), ensure_ascii=False, indent=2))
        except PortfolioError as exc:
            print(f"Kâr/zarar hesaplanamadı: {exc.message}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
