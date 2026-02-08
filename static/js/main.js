// Main JavaScript for Hilda Baci Restaurant Website

// Global variables
let cart = JSON.parse(localStorage.getItem('cart')) || [];
let userCart = {};

// Cart functionality
function addToCart(itemId, quantity = 1, specialRequests = '') {
    fetch(`/api/menu-item/${itemId}`)
        .then(response => response.json())
        .then(item => {
            const cartItem = {
                id: item.id,
                name: item.name,
                price: item.current_price || item.price,
                quantity: quantity,
                special_requests: specialRequests,
                image_url: item.image_url,
                added_at: new Date().toISOString()
            };
            
            const existingItem = cart.find(i => i.id === itemId);
            if (existingItem) {
                existingItem.quantity += quantity;
                if (specialRequests) {
                    existingItem.special_requests = specialRequests;
                }
            } else {
                cart.push(cartItem);
            }
            
            localStorage.setItem('cart', JSON.stringify(cart));
            updateCartCount();
            showToast(`Added ${quantity}x ${item.name} to cart!`, 'success');
            
            // Update cart modal if open
            if (document.getElementById('cartModal').classList.contains('show')) {
                updateCartModal();
            }
        })
        .catch(error => {
            console.error('Error fetching item details:', error);
            showToast('Error adding item to cart', 'danger');
        });
}

function updateCartCount() {
    const cartCount = cart.reduce((total, item) => total + item.quantity, 0);
    const cartBadge = document.getElementById('cartCount');
    if (cartBadge) {
        cartBadge.textContent = cartCount;
        cartBadge.style.display = cartCount > 0 ? 'inline-block' : 'none';
    }
    
    // Update checkout button state
    const checkoutBtn = document.getElementById('checkoutBtn');
    if (checkoutBtn) {
        checkoutBtn.disabled = cartCount === 0;
    }
}

function clearCart() {
    cart = [];
    localStorage.setItem('cart', JSON.stringify(cart));
    updateCartCount();
    updateCartModal();
    showToast('Cart cleared', 'info');
}

function removeFromCart(itemId) {
    cart = cart.filter(item => item.id !== itemId);
    localStorage.setItem('cart', JSON.stringify(cart));
    updateCartCount();
    updateCartModal();
    showToast('Item removed from cart', 'info');
}

function updateCartItemQuantity(itemId, newQuantity) {
    const item = cart.find(i => i.id === itemId);
    if (item) {
        if (newQuantity < 1) {
            removeFromCart(itemId);
        } else {
            item.quantity = newQuantity;
            localStorage.setItem('cart', JSON.stringify(cart));
            updateCartCount();
            updateCartModal();
        }
    }
}

// Cart Modal
function viewCart() {
    const modal = new bootstrap.Modal(document.getElementById('cartModal'));
    updateCartModal();
    modal.show();
}

function updateCartModal() {
    const container = document.getElementById('cartItemsContainer');
    const totalElement = document.getElementById('cartTotal');
    
    if (cart.length === 0) {
        container.innerHTML = `
            <div class="text-center py-4" id="emptyCartMessage">
                <i class="fas fa-shopping-cart fa-3x text-muted mb-3"></i>
                <h5>Your cart is empty</h5>
                <p class="text-muted">Add some delicious dishes from our menu!</p>
                <a href="/menu" class="btn btn-success">
                    <i class="fas fa-utensils me-2"></i>Browse Menu
                </a>
            </div>
        `;
        totalElement.textContent = '0.00';
        return;
    }
    
    let html = '<div class="list-group">';
    let total = 0;
    
    cart.forEach(item => {
        const itemTotal = item.price * item.quantity;
        total += itemTotal;
        
        html += `
            <div class="list-group-item">
                <div class="d-flex justify-content-between align-items-start">
                    <div class="flex-grow-1">
                        <div class="d-flex">
                            ${item.image_url ? 
                                `<img src="/uploads/menu_items/${item.image_url}" 
                                      class="rounded me-3" 
                                      style="width: 60px; height: 60px; object-fit: cover;"
                                      alt="${item.name}">` : 
                                `<div class="rounded me-3 bg-light d-flex align-items-center justify-content-center" 
                                      style="width: 60px; height: 60px;">
                                    <i class="fas fa-utensils text-muted"></i>
                                </div>`
                            }
                            <div>
                                <h6 class="mb-1">${item.name}</h6>
                                <small class="text-muted">₦${item.price.toFixed(2)} each</small>
                                ${item.special_requests ? 
                                    `<br><small class="text-muted"><i>${item.special_requests}</i></small>` : ''
                                }
                            </div>
                        </div>
                    </div>
                    <div class="text-end">
                        <div class="input-group input-group-sm mb-2" style="width: 120px;">
                            <button class="btn btn-outline-secondary" type="button" 
                                    onclick="updateCartItemQuantity(${item.id}, ${item.quantity - 1})">-</button>
                            <input type="text" class="form-control text-center" 
                                   value="${item.quantity}" readonly>
                            <button class="btn btn-outline-secondary" type="button" 
                                    onclick="updateCartItemQuantity(${item.id}, ${item.quantity + 1})">+</button>
                        </div>
                        <div class="h6 mb-0">₦${itemTotal.toFixed(2)}</div>
                        <button class="btn btn-sm btn-outline-danger mt-1" 
                                onclick="removeFromCart(${item.id})">
                            <i class="fas fa-trash"></i>
                        </button>
                    </div>
                </div>
            </div>
        `;
    });
    
    // Add delivery fee and total
    const deliveryFee = 500; // Example delivery fee
    const taxRate = 0.075; // 7.5% tax
    const taxAmount = total * taxRate;
    const grandTotal = total + deliveryFee + taxAmount;
    
    html += `
        </div>
        <div class="mt-4">
            <div class="d-flex justify-content-between mb-2">
                <span>Subtotal:</span>
                <span>₦${total.toFixed(2)}</span>
            </div>
            <div class="d-flex justify-content-between mb-2">
                <span>Delivery Fee:</span>
                <span>₦${deliveryFee.toFixed(2)}</span>
            </div>
            <div class="d-flex justify-content-between mb-2">
                <span>Tax (7.5%):</span>
                <span>₦${taxAmount.toFixed(2)}</span>
            </div>
            <hr>
            <div class="d-flex justify-content-between">
                <strong>Total:</strong>
                <strong>₦${grandTotal.toFixed(2)}</strong>
            </div>
        </div>
    `;
    
    container.innerHTML = html;
    totalElement.textContent = grandTotal.toFixed(2);
}

// Checkout
function checkout() {
    if (cart.length === 0) {
        showToast('Your cart is empty!', 'warning');
        return;
    }
    
    // Check if user has delivery address
    fetch('/api/user/current')
        .then(response => response.json())
        .then(user => {
            if (!user.address || user.address.trim() === '') {
                showToast('Please add a delivery address in your profile', 'warning');
                setTimeout(() => {
                    window.location.href = '/customer/profile';
                }, 2000);
                return;
            }
            
            // Show checkout modal or proceed to checkout
            const deliveryAddress = prompt('Delivery Address:', user.address);
            if (!deliveryAddress) {
                showToast('Delivery address is required', 'warning');
                return;
            }
            
            const specialInstructions = prompt('Special Instructions (optional):', '');
            
            proceedToCheckout(deliveryAddress, specialInstructions || '');
        })
        .catch(error => {
            console.error('Error fetching user data:', error);
            showToast('Error processing checkout', 'danger');
        });
}

function proceedToCheckout(deliveryAddress, specialInstructions) {
    const orderData = {
        cart_items: cart,
        delivery_address: deliveryAddress,
        special_instructions: specialInstructions
    };
    
    fetch('/api/order/create', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify(orderData)
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showToast(`Order #${data.order_number} created successfully!`, 'success');
            clearCart();
            
            const modal = bootstrap.Modal.getInstance(document.getElementById('cartModal'));
            if (modal) {
                modal.hide();
            }
            
            // Redirect to order confirmation page
            setTimeout(() => {
                window.location.href = `/customer/orders#order-${data.order_id}`;
            }, 2000);
        } else {
            showToast(data.error || 'Order creation failed', 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showToast('Network error. Please try again.', 'danger');
    });
}

// Toast notifications
function showToast(message, type = 'info', duration = 3000) {
    // Remove existing toasts
    document.querySelectorAll('.toast').forEach(toast => toast.remove());
    
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    
    const icon = {
        'success': 'check-circle',
        'danger': 'exclamation-circle',
        'warning': 'exclamation-triangle',
        'info': 'info-circle'
    }[type] || 'info-circle';
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="fas fa-${icon} me-2"></i>
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    let toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) {
        toastContainer = document.createElement('div');
        toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
        document.body.appendChild(toastContainer);
    }
    
    toastContainer.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast, {
        autohide: true,
        delay: duration
    });
    bsToast.show();
    
    toast.addEventListener('hidden.bs.toast', () => {
        toast.remove();
    });
}

// Form validation
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const inputs = form.querySelectorAll('[required]');
    let isValid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('is-invalid');
            isValid = false;
            
            // Add error message
            let feedback = input.nextElementSibling;
            if (!feedback || !feedback.classList.contains('invalid-feedback')) {
                feedback = document.createElement('div');
                feedback.className = 'invalid-feedback';
                feedback.textContent = 'This field is required';
                input.parentNode.appendChild(feedback);
            }
        } else {
            input.classList.remove('is-invalid');
            
            // Remove error message
            const feedback = input.nextElementSibling;
            if (feedback && feedback.classList.contains('invalid-feedback')) {
                feedback.remove();
            }
        }
    });
    
    return isValid;
}

// Password strength checker
function checkPasswordStrength(password) {
    const strongRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[!@#$%^&*])(?=.{8,})/;
    const mediumRegex = /^(((?=.*[a-z])(?=.*[A-Z]))|((?=.*[a-z])(?=.*[0-9]))|((?=.*[A-Z])(?=.*[0-9])))(?=.{6,})/;
    
    if (strongRegex.test(password)) {
        return { strength: 'strong', score: 100 };
    } else if (mediumRegex.test(password)) {
        return { strength: 'medium', score: 66 };
    } else if (password.length >= 6) {
        return { strength: 'weak', score: 33 };
    } else {
        return { strength: 'very-weak', score: 0 };
    }
}

// Image preview for file inputs
function setupImagePreview(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    
    if (input && preview) {
        input.addEventListener('change', function() {
            if (this.files && this.files[0]) {
                const reader = new FileReader();
                
                reader.onload = function(e) {
                    preview.src = e.target.result;
                    preview.style.display = 'block';
                };
                
                reader.readAsDataURL(this.files[0]);
            } else {
                preview.style.display = 'none';
            }
        });
    }
}

// Search functionality
function performSearch(query) {
    if (query.length < 2) return;
    
    fetch(`/api/search/menu?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(results => {
            // Update search results display
            const resultsContainer = document.getElementById('searchResults');
            if (resultsContainer) {
                if (results.length === 0) {
                    resultsContainer.innerHTML = '<p class="text-muted">No results found</p>';
                } else {
                    let html = '<div class="list-group">';
                    results.forEach(item => {
                        html += `
                            <a href="/menu?category=${item.category_id}#item-${item.id}" 
                               class="list-group-item list-group-item-action">
                                <div class="d-flex justify-content-between align-items-center">
                                    <div>
                                        <h6 class="mb-1">${item.name}</h6>
                                        <small class="text-muted">${item.category}</small>
                                    </div>
                                    <div class="text-success">₦${item.price.toFixed(2)}</div>
                                </div>
                            </a>
                        `;
                    });
                    html += '</div>';
                    resultsContainer.innerHTML = html;
                }
            }
        })
        .catch(error => {
            console.error('Search error:', error);
        });
}

// Initialize functions on page load
document.addEventListener('DOMContentLoaded', function() {
    // Initialize cart count
    updateCartCount();
    
    // Setup image previews
    setupImagePreview('itemImage', 'imagePreview');
    setupImagePreview('profilePicture', 'profilePreview');
    
    // Setup search
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            performSearch(this.value);
        });
    }
    
    // Add to cart buttons
    document.querySelectorAll('.add-to-cart-btn').forEach(button => {
        button.addEventListener('click', function() {
            const itemId = this.dataset.itemId;
            const quantity = parseInt(this.dataset.quantity || 1);
            addToCart(itemId, quantity);
        });
    });
    
    // Form validation
    document.querySelectorAll('form[data-validate]').forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!validateForm(this.id)) {
                e.preventDefault();
                showToast('Please fill in all required fields correctly', 'warning');
            }
        });
    });
    
    // Auto-dismiss alerts
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
    
    // Enable Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Enable Bootstrap popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
});

// Export functions for use in other scripts
window.restaurantApp = {
    addToCart,
    removeFromCart,
    updateCartItemQuantity,
    clearCart,
    updateCartCount,
    viewCart,
    checkout,
    showToast,
    validateForm,
    checkPasswordStrength,
    performSearch
};