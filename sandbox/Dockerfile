FROM python:3.11.11-slim
RUN pip install --no-cache-dir pytest==8.4.2 coverage==7.10.7
ENV PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 HOME=/tmp
COPY entry.py measure.py mutators.py /opt/runner/
USER 65534:65534
WORKDIR /tmp
ENTRYPOINT ["python", "-I", "/opt/runner/entry.py"]
