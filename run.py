from app import create_app

app = create_app()

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  Restaurant Digital Ordering System API")
    print("="*60)
    print("  API:   http://localhost:5000")
    print("  Docs:  http://localhost:5000/docs")
    print("  QR:    http://localhost:5000/tables/1/qr")
    print("="*60 + "\n")
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)