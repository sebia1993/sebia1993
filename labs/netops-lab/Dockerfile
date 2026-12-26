FROM python:3.12-slim
WORKDIR /lab
COPY netops.py sample.json dashboard.html ./
USER 10001:10001
EXPOSE 8765
CMD ["python", "-B", "netops.py", "serve", "--container"]
