pragma solidity ^0.8.0;

contract SupplyChain {
    struct Product {
        uint id;
        string name;
        string origin;
        string destination;
        uint carbonFootprint;
        string status; // New field for product status
    }

    mapping(uint => Product) public products;
    uint public productCount;

    // Function to add a new product
    function addProduct(
        string memory _name,
        string memory _origin,
        string memory _destination,
        uint _carbonFootprint
    ) public {
        productCount++;
        products[productCount] = Product(
            productCount,
            _name,
            _origin,
            _destination,
            _carbonFootprint,
            "Manufactured" // Default status
        );
    }

    // Function to get a product
    function getProduct(uint _id) public view returns (Product memory) {
        return products[_id];
    }

    // New function to update the status of a product
    function updateStatus(uint _id, string memory _newStatus) public {
        require(products[_id].id != 0, "Product does not exist");
        products[_id].status = _newStatus;
    }
}
