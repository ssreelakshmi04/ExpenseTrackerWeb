class Config:
    SECRET_KEY = 'a_very_secret_and_long_key_for_flask_session_management_example_only'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///site.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False