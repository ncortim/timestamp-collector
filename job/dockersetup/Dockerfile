FROM python:3.14.5-slim

# Keeps Python from generating .pyc files in the container
ENV PYTHONDONTWRITEBYTECODE=1

# Turns off buffering for easier container logging
ENV PYTHONUNBUFFERED=1

# create appuser, set home working directory, chage ownership
RUN useradd -m appuser
WORKDIR /home/appuser/timestamps-job
RUN chown -R appuser:appuser /home/appuser/timestamps-job
USER appuser
ENV PATH=/home/appuser/.local/bin:$PATH

# upgrade pip
RUN python -m pip install --upgrade pip
RUN python -m pip install python-dotenv
RUN ln -s /home/appuser/timestamps-job/timestamp-job /home/appuser/.local/bin/timestamp-job
# copy from local to container as appuser
COPY --chown=appuser:appuser timestamp-job .

ENTRYPOINT [ "timestamp-job" ]
