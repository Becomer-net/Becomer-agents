# Contributing to becomer-agents

We love your input! We want to make contributing to becomer-agents as easy and transparent as possible, whether it's:

- Reporting a bug
- Discussing the current state of the code
- Submitting a fix
- Proposing new features
- Becoming a maintainer

## Development Process

We use GitHub to host code, to track issues and feature requests, as well as accept pull requests.

### Pull Requests

1. Fork the repo and create your branch from `main`
2. If you've added code that should be tested, add tests
3. Ensure the test suite passes
4. Make sure your code follows the style guidelines (use `black` for formatting)
5. Write a clear log message for your commits

### Coding Standards

- **Format**: Use `black` for Python formatting
- **Linting**: Pass `flake8` checks
- **Type hints**: Add type hints where possible
- **Tests**: Maintain or improve test coverage

Run locally before submitting:
```bash
pip install -e ".[dev]"
black becomer_agents
flake8 becomer_agents
pytest tests/
```

## Bug Reports

When reporting bugs, include:

- Your OS and Python version
- Detailed steps to reproduce
- What you expected vs. what happened
- Code snippets that demonstrate the problem
- Your BECOMER API version

## Feature Requests

Feature requests are welcome! Please describe:

- The use case
- Why you need it
- How you'd use it

## License

By contributing, you agree that your contributions will be licensed under its MIT License.

## Code of Conduct

Be respectful and constructive. We're all here to build something great together.
