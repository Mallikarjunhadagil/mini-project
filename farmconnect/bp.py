from flask import Blueprint

bp = Blueprint("fc", __name__, url_prefix="/farmconnect", template_folder="../templates/farmconnect")
