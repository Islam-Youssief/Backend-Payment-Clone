import flask as fl

import api.controllers.files.file_content_get as file_content_get
import api.controllers.files.file_post as file_post
import api.controllers.files.file_preview_get as file_preview_get


files_api = fl.Blueprint('files', __name__, url_prefix='/files')


@files_api.route('', methods=['POST'])
def upload():
    return file_post.FilePostController(fl.request).post()


@files_api.route('/<uuid:file_id>/content', methods=['GET'])
def content(file_id):
    return file_content_get.FileContentGetController(fl.request).get(file_id)


@files_api.route('/<uuid:file_id>/preview', methods=['GET'])
def preview(file_id):
    return file_preview_get.FilePreviewGetController(fl.request).get(file_id)
