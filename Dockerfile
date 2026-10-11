FROM python:3.12.7-slim AS build
WORKDIR /src
COPY app.py .
RUN python -m py_compile app.py

FROM python:3.12.7-slim
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=build /src/app.py .
ENV PYTHONDONTWRITEBYTECODE=1 PORT=8080
USER 10001
EXPOSE 8080
CMD ["python", "app.py"]
