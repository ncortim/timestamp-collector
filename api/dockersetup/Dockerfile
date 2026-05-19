FROM python:3.14.5-slim

# Keeps Python from generating .pyc files in the container
ENV PYTHONDONTWRITEBYTECODE=1

# Turns off buffering for easier container logging
ENV PYTHONUNBUFFERED=1

ARG WHL_FILENAME

RUN useradd -m appuser
WORKDIR /home/appuser/timestamps-api
# RUN mkdir /home/appuser/timestamps-api/logs
RUN chown -R appuser:appuser /home/appuser/timestamps-api
USER appuser
ENV PATH=/home/appuser/.local/bin:$PATH

RUN python -m pip install --upgrade pip

COPY --chown=appuser:appuser dist/ ./dist/

RUN python -m pip install ${WHL_FILENAME}

RUN rm -rf dist

# Web Server Gateway Interface for production deployment
CMD ["uvicorn", "--host", "0.0.0.0", "--port", "8000",  "timestamps_api.main:app"]
