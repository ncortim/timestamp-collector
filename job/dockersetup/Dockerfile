FROM python:3.14.5-slim

# Keeps Python from generating .pyc files in the container
ENV PYTHONDONTWRITEBYTECODE=1

# Turns off buffering for easier container logging
ENV PYTHONUNBUFFERED=1

# expose port and define dis/*.whl variable to pass at build-time to the builder 
ARG WHL_FILENAME
# EXPOSE 8000

# create appuser, set home working directory, chage ownership
RUN useradd -m appuser
WORKDIR /home/appuser/timestamps-job
# RUN mkdir /home/appuser/timestamps-job/logs
# COPY main.py /home/appuser/timestamps-job/
RUN chown -R appuser:appuser /home/appuser/timestamps-job
USER appuser
ENV PATH=/home/appuser/.local/bin:$PATH

# upgrade pip
RUN python -m pip install --upgrade pip

# copy from local to container as appuser
# COPY --chown=appuser:appuser timestamps-job/ .
COPY --chown=appuser:appuser dist/ ./dist/

# install timestamps-job with python package
RUN python -m pip install ${WHL_FILENAME}

# remove distribution file
RUN rm -rf dist

# Web Server Gateway Interface for production deployment
ENTRYPOINT [ "timestamps-job" ]
