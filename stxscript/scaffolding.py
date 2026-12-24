"""
StxScript Project Scaffolding
Creates new StxScript projects with templates and best practices
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

from .clarity_version import DEFAULT_CLARITY_VERSION


class ProjectTemplate:
    """Base class for project templates"""

    # Contract source written under src/ by generate_files()
    main_file = "main.stx"

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    def create_structure(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Create the project directory structure"""
        raise NotImplementedError

    def generate_files(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Generate template files"""
        raise NotImplementedError


class BasicTemplate(ProjectTemplate):
    """Basic StxScript project template"""

    def __init__(self):
        super().__init__(
            name="basic",
            description="Basic StxScript smart contract template"
        )

    def create_structure(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Create basic project structure"""
        directories = [
            "src",
            "tests",
            "docs",
            "scripts",
            "contracts"  # For compiled Clarity contracts
        ]

        for directory in directories:
            (project_path / directory).mkdir(parents=True, exist_ok=True)

    def generate_files(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Generate basic template files"""
        project_name = context["project_name"]

        # Create main contract file
        main_contract = f"""// {project_name} - Basic StxScript Contract
// Generated on {datetime.now().strftime('%Y-%m-%d')}

// Error codes
const ERR_UNAUTHORIZED: uint = 100u;

// The principal that deployed the contract (`this` compiles to tx-sender)
const CONTRACT_OWNER: principal = this;

// Data variables
let counter: uint = 0u;

// Public functions
@public
function increment(): Response<uint, uint> {{
    counter = counter + 1u;
    return ok(counter);
}}

@public
function setCounter(value: uint): Response<uint, uint> {{
    // Only the owner can set the counter
    if (this != CONTRACT_OWNER) {{
        return err(ERR_UNAUTHORIZED);
    }} else {{
        counter = value;
        return ok(value);
    }}
}}

// Read-only functions
@readonly
function getCounter(): uint {{
    return counter;
}}

@readonly
function getOwner(): principal {{
    return CONTRACT_OWNER;
}}
"""
        (project_path / "src" / self.main_file).write_text(main_contract)

        version = context.get("clarity_version", DEFAULT_CLARITY_VERSION)
        # Create package.json equivalent
        project_config = {
            "name": project_name,
            "version": "1.0.0",
            "description": f"StxScript smart contract: {project_name}",
            "main": "src/main.stx",
            "scripts": {
                "build": f"stxscript build src/main.stx contracts/main.clar --clarity-version {version}",
                "check": f"stxscript check src/ --clarity-version {version}",
                "format": "stxscript fmt src/",
                "lint": "stxscript lint src/",
                "test": "clarinet test",
                "deploy": "clarinet deploy",
            },
            "stxscript": {"version": "0.1.0", "target": f"clarity-{version}"},
        }

        with open(project_path / "stx-project.json", 'w') as f:
            json.dump(project_config, f, indent=2)

        # Create README
        readme_content = f"""# {project_name}

A StxScript smart contract for Stacks blockchain.

## Overview

This project demonstrates basic StxScript functionality including:
- Data variables and state management
- Public and read-only functions
- Access control patterns
- Error handling

## Getting Started

### Prerequisites

- StxScript compiler (`stxscript`)
- Clarinet (for testing and deployment)

### Building

```bash
# Compile to Clarity
npm run build
# or
stxscript build src/main.stx contracts/main.clar --clarity-version {version}
```

### Testing

```bash
# Check syntax
npm run check

# Format code
npm run format

# Lint code
npm run lint

# Run tests (requires Clarinet)
npm run test
```

### Project Structure

```
{project_name}/
├── src/              # StxScript source files
│   └── main.stx      # Main contract
├── contracts/        # Compiled Clarity contracts
├── tests/           # Test files
├── docs/            # Documentation
├── scripts/         # Build and deployment scripts
└── stx-project.json # Project configuration
```

## Usage

The contract provides a simple counter that can be incremented and managed:

- `increment()` adds one to the counter and returns the new value.
- `setCounter(value)` sets the counter; only the deployer can call it.
- `getCounter()` and `getOwner()` are read-only.

## Development

This project follows StxScript best practices:

- Clear function signatures with types
- Proper error handling
- Access control patterns
- Comprehensive documentation

For more information about StxScript, visit the [official documentation](https://github.com/cryptuon/stxscript).

## License

MIT License
"""
        (project_path / "README.md").write_text(readme_content)

        # Create .gitignore
        gitignore_content = """# Build outputs
contracts/
*.clar

# Dependencies
node_modules/

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db

# StxScript
.stxscript/
"""
        (project_path / ".gitignore").write_text(gitignore_content)


class NFTTemplate(ProjectTemplate):
    """NFT contract template"""

    main_file = "nft.stx"

    def __init__(self):
        super().__init__(
            name="nft",
            description="Non-Fungible Token (NFT) registry template"
        )

    def create_structure(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Create NFT project structure"""
        directories = [
            "src",
            "tests",
            "assets",
            "metadata",
            "contracts"
        ]

        for directory in directories:
            (project_path / directory).mkdir(parents=True, exist_ok=True)

    def generate_files(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Generate NFT template files"""
        project_name = context["project_name"]

        nft_contract = f"""// {project_name} NFT Contract
// A minimal non-fungible token registry. It is not SIP-009 compliant yet:
// that needs string types and the Stacks NFT built-ins, which StxScript
// does not expose yet.

// Error codes
const ERR_OWNER_ONLY: uint = 100u;
const ERR_NOT_TOKEN_OWNER: uint = 101u;

// The principal that deployed the contract (`this` compiles to tx-sender)
const CONTRACT_OWNER: principal = this;

// Data variables
let lastTokenId: uint = 0u;

// Data maps: token id -> owner
map tokenOwners<uint, principal>;

// Read-only functions
@readonly
function getLastTokenId(): uint {{
    return lastTokenId;
}}

@readonly
function getOwner(tokenId: uint): optional<principal> {{
    return tokenOwners.get(tokenId);
}}

// Transfer a token you own
@public
function transfer(tokenId: uint, recipient: principal): Response<bool, uint> {{
    if (tokenOwners.get(tokenId) != some(this)) {{
        return err(ERR_NOT_TOKEN_OWNER);
    }} else {{
        tokenOwners.set(tokenId, recipient);
        return ok(true);
    }}
}}

// Mint a new token (owner only)
@public
function mint(recipient: principal): Response<uint, uint> {{
    if (this != CONTRACT_OWNER) {{
        return err(ERR_OWNER_ONLY);
    }} else {{
        lastTokenId = lastTokenId + 1u;
        tokenOwners.set(lastTokenId, recipient);
        return ok(lastTokenId);
    }}
}}
"""
        (project_path / "src" / self.main_file).write_text(nft_contract)


class TokenTemplate(ProjectTemplate):
    """Fungible token template"""

    main_file = "token.stx"

    def __init__(self):
        super().__init__(
            name="token",
            description="Fungible token ledger template"
        )

    def create_structure(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Create token project structure"""
        directories = [
            "src",
            "tests",
            "docs",
            "contracts"
        ]

        for directory in directories:
            (project_path / directory).mkdir(parents=True, exist_ok=True)

    def generate_files(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Generate token template files"""
        project_name = context["project_name"]

        token_contract = f"""// {project_name} Token Contract
// A minimal fungible token ledger. It is not SIP-010 compliant yet: that
// needs string types and the Stacks token built-ins, which StxScript does
// not expose yet.

// Token constants
const TOKEN_DECIMALS: uint = 6u;

// Error codes
const ERR_UNAUTHORIZED: uint = 100u;
const ERR_INSUFFICIENT_BALANCE: uint = 101u;

// The principal that deployed the contract (`this` compiles to tx-sender)
const CONTRACT_OWNER: principal = this;

// Data variables
let totalSupply: uint = 0u;

// Token balances
map balances<principal, uint>;

// Read-only functions
@readonly
function getBalance(account: principal): uint {{
    return balances.get(account) ?? 0u;
}}

@readonly
function getTotalSupply(): uint {{
    return totalSupply;
}}

@readonly
function getDecimals(): uint {{
    return TOKEN_DECIMALS;
}}

// Transfer tokens from the caller to a recipient
@public
function transfer(amount: uint, recipient: principal): Response<bool, uint> {{
    if ((balances.get(this) ?? 0u) < amount) {{
        return err(ERR_INSUFFICIENT_BALANCE);
    }} else {{
        balances.set(this, (balances.get(this) ?? 0u) - amount);
        balances.set(recipient, (balances.get(recipient) ?? 0u) + amount);
        return ok(true);
    }}
}}

// Mint new tokens (owner only)
@public
function mint(recipient: principal, amount: uint): Response<bool, uint> {{
    if (this != CONTRACT_OWNER) {{
        return err(ERR_UNAUTHORIZED);
    }} else {{
        balances.set(recipient, (balances.get(recipient) ?? 0u) + amount);
        totalSupply = totalSupply + amount;
        return ok(true);
    }}
}}
"""
        (project_path / "src" / self.main_file).write_text(token_contract)


class DeFiTemplate(ProjectTemplate):
    """DeFi protocol template"""

    main_file = "defi.stx"

    def __init__(self):
        super().__init__(
            name="defi",
            description="DeFi template: a minimal deposit vault"
        )

    def create_structure(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Create DeFi project structure"""
        directories = [
            "src",
            "tests",
            "docs",
            "contracts"
        ]

        for directory in directories:
            (project_path / directory).mkdir(parents=True, exist_ok=True)

    def generate_files(self, project_path: Path, context: Dict[str, Any]) -> None:
        """Generate DeFi template files"""
        project_name = context["project_name"]

        defi_contract = f"""// {project_name} DeFi Protocol
// A minimal deposit vault: it keeps a ledger of deposits per principal.
// It does not move STX or tokens yet: that needs the Stacks built-ins
// (stx-transfer?, contract-call? to a token), which StxScript does not
// expose yet.

// Error codes
const ERR_ZERO_AMOUNT: uint = 100u;
const ERR_INSUFFICIENT_BALANCE: uint = 101u;

// Pool state
let totalDeposits: uint = 0u;

// Deposits per principal
map deposits<principal, uint>;

// Read-only functions
@readonly
function getDeposit(account: principal): uint {{
    return deposits.get(account) ?? 0u;
}}

@readonly
function getTotalDeposits(): uint {{
    return totalDeposits;
}}

// Record a deposit for the caller
@public
function deposit(amount: uint): Response<bool, uint> {{
    if (amount == 0u) {{
        return err(ERR_ZERO_AMOUNT);
    }} else {{
        deposits.set(this, (deposits.get(this) ?? 0u) + amount);
        totalDeposits = totalDeposits + amount;
        return ok(true);
    }}
}}

// Record a withdrawal for the caller
@public
function withdraw(amount: uint): Response<bool, uint> {{
    if ((deposits.get(this) ?? 0u) < amount) {{
        return err(ERR_INSUFFICIENT_BALANCE);
    }} else {{
        deposits.set(this, (deposits.get(this) ?? 0u) - amount);
        totalDeposits = totalDeposits - amount;
        return ok(true);
    }}
}}
"""
        (project_path / "src" / self.main_file).write_text(defi_contract)


# Template registry
TEMPLATES = {
    "basic": BasicTemplate(),
    "nft": NFTTemplate(),
    "token": TokenTemplate(),
    "defi": DeFiTemplate()
}


def create_project(
    project_path: Path,
    template_name: str = "basic",
    verbose: bool = False,
    clarity_version: int = DEFAULT_CLARITY_VERSION,
) -> None:
    """Create a new StxScript project using the specified template"""

    if template_name not in TEMPLATES:
        raise ValueError(f"Unknown template: {template_name}. Available: {', '.join(TEMPLATES.keys())}")

    template = TEMPLATES[template_name]
    project_name = project_path.name

    if verbose:
        print(f"Creating {template.description}...")

    # Create project context
    context = {
        "project_name": project_name,
        "template_name": template_name,
        "clarity_version": clarity_version,
        "creation_date": datetime.now().isoformat(),
    }

    # Create directory structure
    project_path.mkdir(parents=True, exist_ok=True)
    template.create_structure(project_path, context)

    if verbose:
        print("✅ Created directory structure")

    # Generate template files
    template.generate_files(project_path, context)
    contract = Path(template.main_file).stem
    (project_path / "Clarinet.toml").write_text(
        f"[project]\nname = {json.dumps(project_name)}\n\n"
        f'[contracts.{contract}]\npath = "contracts/{contract}.clar"\n'
        f'clarity_version = {clarity_version}\nepoch = "4.0"\n'
    )

    if verbose:
        print("✅ Generated template files")
        print(f"📁 Project structure:")
        _print_directory_tree(project_path)


def _print_directory_tree(path: Path, prefix: str = "", max_depth: int = 3, current_depth: int = 0) -> None:
    """Print directory tree structure"""
    if current_depth >= max_depth:
        return

    items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name))

    for i, item in enumerate(items):
        is_last = i == len(items) - 1
        current_prefix = "└── " if is_last else "├── "
        print(f"{prefix}{current_prefix}{item.name}")

        if item.is_dir() and not item.name.startswith('.'):
            next_prefix = prefix + ("    " if is_last else "│   ")
            _print_directory_tree(item, next_prefix, max_depth, current_depth + 1)


def list_templates() -> Dict[str, str]:
    """List available project templates"""
    return {name: template.description for name, template in TEMPLATES.items()}


if __name__ == "__main__":
    # Example usage
    test_project = Path("test-project")
    create_project(test_project, "basic", verbose=True)
