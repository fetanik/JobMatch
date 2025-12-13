class Config:
    SECRET_KEY = 'supersecretkey123'

    SQLALCHEMY_DATABASE_URI = (
        'mysql://root:1111*7777@localhost:3307/jobmatch_db'
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    DEBUG = True
