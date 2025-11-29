# User Management Backend

This is a Flask-based web interface to manage users for the Color Trading Game.

## Setup

1.  Navigate to the `backend` directory:
    ```bash
    cd backend
    ```

2.  Install the required dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Running the App

1.  Run the Flask application:
    ```bash
    python app.py
    ```

2.  Open your web browser and go to:
    `http://127.0.0.1:5000`

## Features

-   **Dashboard**: View all registered users and their balances.
-   **Add User**: Create new users with a starting balance.
-   **Edit User**: Update passwords and balances for existing users.
-   **Delete User**: Remove users from the database.

## Note

The application connects to the `users.db` file located in the parent directory (`../users.db`). Ensure this file exists (it is created by the game `main.py`).
