from pathlib import Path

from fastapi.templating import Jinja2Templates

from app import affichage

BASE_DIR = Path(__file__).parent

templates = Jinja2Templates(directory=BASE_DIR / "templates")
templates.env.filters |= {"jour": affichage.jour, "euros": affichage.euros}
templates.env.globals["aujourdhui"] = affichage.aujourdhui
