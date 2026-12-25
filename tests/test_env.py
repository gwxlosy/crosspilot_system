"""Minimal smoke tests for the T1.1 engineering baseline."""

from __future__ import annotations

import importlib.metadata

import crosspilot


def test_package_importable() -> None:
    assert crosspilot.__file__ is not None


def test_editable_install_registered() -> None:
    assert importlib.metadata.version("crosspilot") == "0.1.0"


# TODO(T1.2): 在这里追加领域模型的构造与校验用例
