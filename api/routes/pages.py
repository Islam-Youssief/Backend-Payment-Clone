import flask as fl


pages = fl.Blueprint('pages', __name__)


@pages.route('/')
def index():
    return fl.send_from_directory(fl.current_app.static_folder, 'index.html')
