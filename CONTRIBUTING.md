# 🤝 Contributing to CloudWhisper · 云心私语

Thank you for your interest in contributing to CloudWhisper! This is a young open-source project, and your contributions make a real difference.

---

## 🌍 Language

- **Issues & PRs**: English is preferred for global reach. Chinese is also welcome!
- **Code**: English for all code, comments, and variable names.
- **Documentation**: Bilingual (English + Chinese) when possible.

---

## 🚀 Quick Start

```bash
# 1. Fork the repository on GitHub
# 2. Clone your fork
git clone https://github.com/YOUR_USERNAME/CloudWhisper.git
cd CloudWhisper

# 3. Create a virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create a feature branch
git checkout -b feature/your-feature-name
```

---

## 📋 How to Contribute

### 🐛 Reporting Bugs

Before submitting a bug report:
- Search existing issues to avoid duplicates
- Use the **Bug Report** issue template
- Include: Python version, OS, reproduction steps, expected vs actual behavior

### 💡 Suggesting Features

- Open a **Feature Request** issue
- Describe the feature and its use case clearly
- Explain why it would benefit the project

### 🔧 Pull Requests

**Code style:**
- Follow PEP 8 (we use `ruff` for linting)
- Add type hints to all function signatures
- Keep functions small and focused (one responsibility each)
- Write docstrings for public APIs

**Process:**
1. Fork the repository
2. Create a branch: `feature/your-feature` or `fix/bug-description`
3. Make your changes with tests
4. Run tests: `pytest tests/`
5. Submit a Pull Request with a clear description

**PR Title Convention:**
```
feat: add new character type for anime fans
fix: resolve Redis connection timeout issue
docs: add bilingual README for Japanese
refactor: extract memory system into separate module
test: add emotion detection unit tests
```

### 🧪 Writing Tests

- Place tests in `tests/` directory
- Name test files: `test_<module_name>.py`
- Use descriptive test names: `test_emotion_detection_returns_anxious_for_worry_text`
- Aim for >80% test coverage on core modules

```python
# Example test structure
import pytest
from src.models.emotion import EmotionDetector

class TestEmotionDetector:
    def test_detects_happy_emotion(self):
        detector = EmotionDetector()
        result = detector._detect_via_keywords("I'm so happy today!")
        assert result.emotion.value == "happy"

    def test_detects_sad_emotion(self):
        detector = EmotionDetector()
        result = detector._detect_via_keywords("I feel really sad...")
        assert result.emotion.value == "sad"
```

---

## 📐 Design Principles

When contributing to CloudWhisper, keep these principles in mind:

1. **Emotional warmth > technical perfection** — A slightly imperfect response that feels warm is better than a technically perfect response that's cold.

2. **Safety first** — Any PR involving user data or emotional support must include crisis detection and privacy protections.

3. **Accessibility** — Code should be readable by developers of all skill levels. Good documentation beats clever code.

4. **Bilingual by default** — Add English AND Chinese comments/documentation for features used by Chinese-speaking developers.

5. **Graceful degradation** — Systems should work even when optional dependencies (Redis, Qdrant) are unavailable.

---

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT License.

---

## 🙏 Recognition

All contributors will be recognized in:
- The README.md contributors section
- The GitHub releases page
- Our hearts 💙

---

**Questions? Open an issue or reach out — we're a friendly community!**
