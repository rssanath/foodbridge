from flask import Blueprint

bp = Blueprint('ngo', __name__)

from app.ngo import routes
