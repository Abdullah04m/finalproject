# MAKHZOON

This is a simple **Flask web application** for managing products and stock movements (stock in / stock out).
The project was built as a **CS50 final project** using Python, Flask, and SQLite.

## Features

* User registration and login
* Add and manage products
* Stock in (add quantity)
* Stock out (remove quantity)
* View current stock quantity
* Simple reports page
* SQLite database

## Technologies Used

* Python
* Flask
* SQLite
* HTML / Jinja templates
* Flask-Session

## Project Structure

```
finalproject/
│── app.py              # Main Flask application
│── helpers.py          # Helper functions (login required, apology, etc.)
│── makhzoon.db         # SQLite database
│── requirements.txt    # Python dependencies
│── templates/          # HTML templates
│── flask_session/      # Session files
```

## Installation

1. Clone the repository or download the project files.
2. Create a virtual environment (optional but recommended).
3. Install dependencies:

```
pip install -r requirements.txt
```

## Running the Application

From the `finalproject` directory, run:

```
python app.py
```

Then open your browser and go to:

```
http://127.0.0.1:5000/
```

## Database

* The application uses **SQLite**.
* Database file: `makhzoon.db`
* Tables include users, products, and stock movements.

## Notes

* This project is for educational purposes.
* Session data is stored locally using Flask-Session.
* You can extend the project by adding search, export reports, or role management.

## Author

Abdullah Muraga
