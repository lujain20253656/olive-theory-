"""Start with: python app.py. Local demonstration server only."""
from olive_theory import create_app
app = create_app()
if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
