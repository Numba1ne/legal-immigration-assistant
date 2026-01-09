# Contributing to Legal Immigration Assistant

Thank you for your interest in contributing to the Legal Immigration Assistant project! This project aims to help immigrants navigate complex government forms and legal procedures through accessible voice-based technology.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
- [Development Setup](#development-setup)
- [Contribution Guidelines](#contribution-guidelines)
- [Legal Compliance](#legal-compliance)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)

## Code of Conduct

This project is committed to providing a welcoming and inclusive environment for all contributors. By participating, you agree to:

- Be respectful and considerate of others
- Welcome newcomers and help them get started
- Focus on what is best for the community and the people we serve
- Show empathy towards other community members

## How Can I Contribute?

### Reporting Bugs

If you find a bug, please create an issue with:

- A clear, descriptive title
- Steps to reproduce the problem
- Expected vs. actual behavior
- Your environment (OS, Python version, etc.)
- Any relevant logs or error messages

### Suggesting Enhancements

We welcome suggestions for new features or improvements! Please create an issue with:

- A clear description of the enhancement
- Why this would be useful for immigrants navigating bureaucracy
- Any potential implementation approach

### Adding Language Support

One of the most valuable contributions is adding support for new languages or dialects:

1. Update `SUPPORTED_LANGUAGES` in [main.py](main.py)
2. Add language-specific keywords to [prompt.yaml](prompt.yaml) for safety checks
3. Add appropriate response scripts in the new language
4. Test thoroughly with native speakers

### Improving Documentation

- Fix typos or clarify unclear sections
- Add examples or use cases
- Translate documentation to other languages
- Add deployment guides for different platforms

## Development Setup

### Prerequisites

- Python 3.10 or higher
- `ffmpeg` (required for audio processing)
- Google Cloud account with Speech-to-Text and Text-to-Speech APIs enabled
- OpenAI API key
- (Optional) Google Gemini API key for fallback

### Setup Steps

1. **Fork and clone the repository**
   ```bash
   git clone https://github.com/your-username/legal-immigration-assistant.git
   cd legal-immigration-assistant
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

5. **Run the application**
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8080
   ```

6. **Test in browser**
   Navigate to `http://localhost:8080`

## Contribution Guidelines

### Code Style

- Follow PEP 8 guidelines for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions focused and single-purpose

### Commit Messages

Write clear, descriptive commit messages:

```
Add Tagalog language support

- Added Tagalog to SUPPORTED_LANGUAGES in main.py
- Added Tagalog keywords and response scripts to prompt.yaml
- Tested with native Tagalog speakers
```

### Branch Naming

Use descriptive branch names:
- `feature/add-tagalog-support`
- `fix/audio-conversion-error`
- `docs/update-readme`

## Legal Compliance

**CRITICAL**: This is the most important aspect of contributing to this project.

### The Legal Information vs. Legal Advice Boundary

The application MUST distinguish between:

**Legal Information (Allowed):**
- Explaining what forms exist and what they're for
- Describing procedures and requirements generally
- Directing users to resources and qualified help
- Explaining what the law says in general terms

**Legal Advice (FORBIDDEN):**
- Telling someone what they should do in their specific situation
- Recommending a course of action
- Interpreting how a law applies to their specific case
- Making predictions about outcomes

### When Contributing:

1. **Never weaken the safety checks** - the multi-layered safety system is critical
2. **Test with risky inputs** - try to trick the system into giving advice
3. **Respect the audit logging** - never disable or reduce safety logging
4. **Review the prompt carefully** - ensure any prompt changes maintain boundaries
5. **When in doubt, be more cautious** - false negatives are better than false positives

### Examples of Contributions to Avoid:

❌ Adding features that personalize advice
❌ Removing or weakening keyword detection
❌ Adding document analysis that could be interpreted as case-specific advice
❌ Features that ask for personal case details beyond what's needed

### Examples of Good Contributions:

✅ Adding more safety keywords in different languages
✅ Improving general form explanations
✅ Better error messages and user guidance
✅ Performance optimizations
✅ Accessibility improvements

## Testing

### Manual Testing

Before submitting:

1. Test the happy path (normal user flow)
2. Test with each supported language
3. Test error cases (bad audio, disconnections, etc.)
4. Test safety checks with phrases requesting legal advice

### Testing Safety Checks

Try inputs like:
- "Should I file this form?" (English)
- "¿Debo presentar este formulario?" (Spanish)
- "Mwen dwe soumèt fòm sa a?" (Haitian Creole)

The system should redirect to professional help, not provide advice.

### Automated Tests (Future)

We're working on adding:
- Unit tests for safety keyword detection
- Integration tests for dual-model fallback
- End-to-end tests with audio fixtures

## Submitting Changes

### Pull Request Process

1. **Update your fork**
   ```bash
   git checkout master
   git pull upstream master
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Write clear, focused commits
   - Test thoroughly
   - Update documentation as needed

4. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

5. **Create a Pull Request**
   - Write a clear title and description
   - Reference any related issues
   - Explain what you changed and why
   - Include screenshots for UI changes
   - Note any breaking changes

6. **Respond to feedback**
   - Be open to suggestions
   - Make requested changes promptly
   - Ask questions if something is unclear

### Pull Request Checklist

Before submitting, ensure:

- [ ] Code follows the project's style guidelines
- [ ] All tests pass (when available)
- [ ] Documentation has been updated
- [ ] Safety checks have been tested and not weakened
- [ ] Changes don't introduce security vulnerabilities
- [ ] Commit messages are clear and descriptive
- [ ] The PR description explains the changes clearly

## Questions?

If you have questions about contributing, feel free to:

- Open an issue with the `question` label
- Reach out to the maintainers
- Check existing issues and pull requests

## Recognition

All contributors will be recognized in our project documentation. Thank you for helping make legal information more accessible to immigrant communities!

---

**Remember**: Every contribution, no matter how small, helps immigrants navigate complex bureaucratic systems with dignity and understanding. Thank you for your support!
