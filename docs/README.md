# StxScript Documentation

Welcome to the StxScript documentation! StxScript is a TypeScript-inspired transpiler for Stacks blockchain smart contracts. Version 0.3.0 is experimental: check generated Clarity with `clarinet check` before deploying.

## Documentation Index

### Getting Started
- [Installation Guide](installation.md) - How to install and set up StxScript
- [Quick Start](quick-start.md) - Get up and running in 5 minutes
- [Examples](examples.md) - Real-world examples and code snippets

### Language Reference
- [Language Reference](language-reference.md) - Complete language syntax and features
- [CLI Reference](cli.md) - Command-line interface guide

### API & Tools
- [API Documentation](api.md) - Python API reference
- [Testing Framework](testing.md) - Contract testing with mocks
- [Package Manager](package-manager.md) - Dependency management

### IDE Support
- [VS Code Extension](ide-setup.md) - Full IDE integration with LSP

### Development
- [Contributing](contributing.md) - How to contribute to StxScript
- [Development Roadmap](roadmap.md) - Feature timeline and milestones

## Current Features (v0.3.0)

### Language Features
- Variables and constants with type inference
- Functions with decorators (`@public`, `@readonly`)
- Control flow (if/else, match expressions)
- Loops (for, while)
- Data structures (lists, tuples, maps, optionals)
- Generic types and type aliases
- Lambda expressions
- Traits and interfaces
- Import/export system

### Developer Tools
- **CLI**: Modern subcommand interface with watch mode
- **Formatter**: AST-based code formatting
- **Linter**: Static analysis with security rules
- **LSP Server**: Full language server for IDE integration
- **VS Code Extension**: Syntax highlighting, autocomplete, go to definition
- **Testing Framework**: Contract testing with mock blockchain
- **Package Manager**: Dependency management with semantic versioning
- **Documentation Generator**: Auto-generate HTML/Markdown docs

## Quick Links

- **New to StxScript?** Start with the [Installation Guide](installation.md)
- **Want examples?** Check out [Examples](examples.md)
- **Need API docs?** See [API Documentation](api.md)
- **Want to contribute?** Read [Contributing](contributing.md)

## Contributing to Documentation

Found an error or want to improve the docs? We welcome contributions!

1. Fork the repository
2. Edit the documentation files
3. Submit a pull request

All documentation is written in Markdown and stored in this `docs/` directory.
