# File upload

Ways to send a file from the browser to the server. They differ in who receives the bytes, how large a file can be, and what happens when the connection drops.

## Methods

### Multipart form (`multipart/form-data`)

The body is split into parts, and the file is one of them. This is what an HTML form with a file input sends.

- **Pros:** works in every browser and framework, carries several files and text fields together, the server can check the file before saving it.
- **Cons:** the bytes pass through the application server, and a failed upload starts again from zero.

### Raw binary body

The request body is the file itself, with its type in `Content-Type`.

- **Pros:** no encoding or parsing, easy to stream.
- **Cons:** one file per request, and the name or any other field must go in a header or the URL.

### Base64 inside JSON

The file is turned into text and sent as a JSON field.

- **Pros:** fits an API that only accepts JSON.
- **Cons:** about 33% larger, and the whole body is usually held in memory to decode it.

### Presigned URL

The server signs a temporary link, and the browser uploads straight to object storage such as S3.

- **Pros:** the bytes never touch the application server, so it scales well.
- **Cons:** needs a storage service and CORS setup, takes two requests, and the file can only be checked after it is stored.

### Chunked / resumable (tus, S3 multipart)

The file is sent in pieces, and only the missing pieces are sent again after a failure.

- **Pros:** survives weak networks and handles very large files.
- **Cons:** the most code: the server tracks, joins and cleans up the pieces.

## Comparison

| Method | File size | Resumes after a failure | Load on our server | Complexity |
|---|---|---|---|---|
| Multipart form | Small to medium | No | Medium | Low |
| Raw binary | Small to medium | No | Medium | Low |
| Base64 in JSON | Tiny | No | High | Low |
| Presigned URL | Large (one S3 `PUT` allows 5 GB) | No | Very low | Medium |
| Chunked / resumable | Very large | Yes | Depends on where the pieces go | High |

## When to use which

| Situation | Choice |
|---|---|
| Documents and images from a web form | Multipart form |
| One service sending one file to another | Raw binary |
| A small icon in a JSON-only API | Base64 |
| Large files or many users, with cloud storage | Presigned URL |
| Videos, or users on weak networks | Chunked / resumable |

## In this project

Multipart form. Files are at most 10 MB, Flask reads them from `request.files`, and each file is checked before it is saved.

## Rules for any method

- Set a size limit; Flask has none by default.
- Allow a short list of extensions, and check the first bytes too. The extension and `Content-Type` come from the client and can be faked.
- Save under a generated name, outside the folder that serves static files.
- Send `X-Content-Type-Options: nosniff` when returning the file.

## Sources

- [Flask: uploading files](https://flask.palletsprojects.com/en/stable/patterns/fileuploads/)
- [OWASP: file upload cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)
- [AWS: patterns for uploading files to S3](https://aws.amazon.com/blogs/compute/patterns-for-building-an-api-to-upload-files-to-amazon-s3)
- [MDN: using files from web applications](https://developer.mozilla.org/en-US/docs/Web/API/File_API/Using_files_from_web_applications)
