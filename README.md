 # DyleDive Backend

 Welcome to the backend server for the DyleDive Style Quiz application. This server manages user data, quiz logic, and leverages Google's Gemini API for advanced AI-powered style analysis and recommendations.

 ## ✨ Features

 *   **Quiz Logic**: Manages the questions and answers for the style quiz.
 *   **AI-Powered Analysis**: Integrates with the Google Gemini API to provide personalized style feedback.
 *   **Firebase Integration**: Uses Google Firebase for database storage and potentially user authentication.

 ## 🛠️ Technologies Used

 *   **Python**: The core language for the backend logic.
 *   **Flask/FastAPI**: (Assumed) A web framework for building the API.
 *   **Google Firebase**: Used as the primary data store.
 *   **Google Gemini API**: For generative AI capabilities.

 ## 🚀 Getting Started

 Follow these instructions to get a local copy of the project up and running for development and testing purposes.

 ### Prerequisites

 *   Python 3.8+
 *   `pip` (Python package installer)
 *   A Google Firebase project.
 *   An API key for the Google Gemini API.

 ### ⚙️ Installation & Setup

 1.  **Clone the repository:**
    ```sh
    git clone <your-repository-url>
    cd DyleDive_Backend
    ```

 2.  **Create and activate a virtual environment:**
    *   On macOS and Linux:
        ```sh
        python3 -m venv venv
        source venv/bin/activate
        ```
    *   On Windows:
        ```sh
        python -m venv venv
        .\venv\Scripts\activate
        ```

 3.  **Install dependencies:**
    *(Note: A `requirements.txt` file should be created containing all project dependencies. If it doesn't exist, you can create one with `pip freeze > requirements.txt` after installing packages.)*
    ```sh
    pip install -r requirements.txt
    ```

 4.  **Set up environment variables:**
    Create a file named `.env` in the root of the project directory by copying the example below.

    ```
    FIREBASE_CRED_PATH="your-firebase-service-account-key.json"
    GEMINI_API_KEY="your-gemini-api-key"
    ```

    *   `FIREBASE_CRED_PATH`: The filename of your Firebase service account JSON key.
    *   `GEMINI_API_KEY`: Your API key obtained from Google AI Studio.

 5.  **Add Firebase Credentials:**
    *   Go to your Firebase Console.
    *   Navigate to **Project Settings** > **Service accounts**.
    *   Click **"Generate new private key"** and download the JSON file.
    *   Place this file in the root of the project directory and rename it to match the `FIREBASE_CRED_PATH` value in your `.env` file.

    > **Security Note:** The `.gitignore` file is correctly configured to prevent the `.env` file and the Firebase credentials JSON from being committed to version control.

 ### ▶️ Running the Application

 Once the setup is complete, you can start the server.

 ```sh
 # (Assuming the main entry point is app.py)
 python app.py
 ```

 The server should now be running on a local port (e.g., `http://127.0.0.1:5000`).

 ## 📝 API Endpoints

 This section should document the available API endpoints. Here is an example structure:

 ### `/api/quiz/submit`

 *   **Method**: `POST`
 *   **Description**: Submits a user's quiz answers for analysis.
 *   **Body**:
    ```json
    {
      "userId": "user123",
      "answers": [
        {"questionId": "q1", "answer": "A"},
        {"questionId": "q2", "answer": "C"}
      ]
    }
    ```
 *   **Success Response**:
    *   **Code**: `200 OK`
    *   **Content**:
      ```json
      {
        "styleProfile": "Bohemian Chic",
        "recommendations": "..."
      }
      ```

 ## 🤝 Contributing

 Contributions are what make the open-source community such an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.

 1.  Fork the Project
 2.  Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
 3.  Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
 4.  Push to the Branch (`git push origin feature/AmazingFeature`)
 5.  Open a Pull Request