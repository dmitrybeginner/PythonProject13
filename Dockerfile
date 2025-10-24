# 1. Base Image
FROM python:3.10-slim

# 2. Set environment variables
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# 3. Set work directory
WORKDIR /app

# 4. Install poetry
RUN pip install poetry

# 5. Copy poetry dependency files
COPY poetry.lock pyproject.toml /app/

# 6. Install dependencies
RUN poetry config virtualenvs.create false && poetry install --only main --no-interaction --no-ansi

# 7. Copy project
COPY . /app/

# 8. Add and configure entrypoint
COPY ./entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh
ENTRYPOINT ["/app/entrypoint.sh"]

# 9. Expose port
EXPOSE 8000

# 10. Set default command
CMD ["gunicorn", "core.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "4"]
