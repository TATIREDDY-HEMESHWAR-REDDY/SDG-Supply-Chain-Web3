// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title SupplyChain
/// @notice Tracks shipments from manufacturer to retailer with role-based access
///         and an append-only, on-chain status history.
contract SupplyChain {
    enum Role { None, Manufacturer, Transporter, Retailer }
    enum Status { Manufactured, InTransit, Delivered, Received }

    struct Product {
        uint256 id;
        string name;
        string origin;
        string destination;
        uint256 carbonGrams; // estimated CO2e for the route, in grams
        address manufacturer;
        Status status;
        uint256 createdAt;
    }

    struct StatusChange {
        Status status;
        address by;
        uint256 at;
    }

    address public immutable admin;
    uint256 public productCount;
    mapping(address => Role) public roles;
    mapping(uint256 => Product) private products;
    mapping(uint256 => StatusChange[]) private history;

    event RoleGranted(address indexed account, Role role);
    event ProductAdded(uint256 indexed id, string name, address indexed manufacturer, uint256 carbonGrams);
    event StatusChanged(uint256 indexed id, Status status, address indexed by);

    error NotAdmin();
    error WrongRole(Role required);
    error UnknownProduct(uint256 id);
    error AlreadyFinal(uint256 id);
    error EmptyField();

    constructor() {
        admin = msg.sender;
    }

    modifier onlyAdmin() {
        if (msg.sender != admin) revert NotAdmin();
        _;
    }

    modifier onlyRole(Role required) {
        if (roles[msg.sender] != required) revert WrongRole(required);
        _;
    }

    function grantRole(address account, Role role) external onlyAdmin {
        roles[account] = role;
        emit RoleGranted(account, role);
    }

    function addProduct(
        string calldata name,
        string calldata origin,
        string calldata destination,
        uint256 carbonGrams
    ) external onlyRole(Role.Manufacturer) returns (uint256 id) {
        if (bytes(name).length == 0 || bytes(origin).length == 0 || bytes(destination).length == 0) revert EmptyField();
        id = ++productCount;
        products[id] = Product(id, name, origin, destination, carbonGrams, msg.sender, Status.Manufactured, block.timestamp);
        history[id].push(StatusChange(Status.Manufactured, msg.sender, block.timestamp));
        emit ProductAdded(id, name, msg.sender, carbonGrams);
    }

    /// @notice Moves a product one step forward. Steps can't be skipped or undone,
    ///         and each step can only be made by the role responsible for it:
    ///         Manufactured -> InTransit (transporter) -> Delivered (transporter) -> Received (retailer)
    function advance(uint256 id) external {
        Product storage p = products[id];
        if (p.id == 0) revert UnknownProduct(id);
        if (p.status == Status.Received) revert AlreadyFinal(id);

        Status next = Status(uint8(p.status) + 1);
        Role required = next == Status.Received ? Role.Retailer : Role.Transporter;
        if (roles[msg.sender] != required) revert WrongRole(required);

        p.status = next;
        history[id].push(StatusChange(next, msg.sender, block.timestamp));
        emit StatusChanged(id, next, msg.sender);
    }

    function getProduct(uint256 id) external view returns (Product memory) {
        if (products[id].id == 0) revert UnknownProduct(id);
        return products[id];
    }

    function getHistory(uint256 id) external view returns (StatusChange[] memory) {
        if (products[id].id == 0) revert UnknownProduct(id);
        return history[id];
    }
}
