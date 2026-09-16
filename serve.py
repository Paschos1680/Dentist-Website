import os
from app import create_app
from waitress import serve

if __name__ == '__main__':
    application = create_app()
    serve(application, host=os.getenv('HOST', '127.0.0.1'), port=int(os.getenv('PORT', '5000')),
          threads=8, max_request_body_size=8192, channel_timeout=30)
