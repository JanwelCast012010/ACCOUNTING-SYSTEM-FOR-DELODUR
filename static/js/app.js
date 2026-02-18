// Full Accounting System - Frontend JavaScript

// Global state
let currentAccounts = [];
let currentCustomers = [];
let dashboardChartInstances = [];
let lastDashboardPayload = null;

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
    console.log('DOM loaded, initializing system...');
    setupNavigation();
    // Load dropdown first so options exist, then set current company (keeps header and dropdown in sync)
    await loadCompaniesDropdown();
    await loadCurrentCompanyAndUpdateHeader();
    
    const companySelect = document.getElementById('company-select');
    if (companySelect) {
        companySelect.addEventListener('change', onCompanyChange);
    }
    
    // Sticky header mini-brand and Back to top button
    const contentArea = document.getElementById('content-area') || document.querySelector('.content-area');
    const topHeader = document.querySelector('.top-header');
    const backToTopBtn = document.getElementById('back-to-top');
    if (contentArea && topHeader) {
        const handleHeaderScroll = () => {
            if (contentArea.scrollTop > 12) {
                topHeader.classList.add('top-header--scrolled');
            } else {
                topHeader.classList.remove('top-header--scrolled');
            }
            if (backToTopBtn) {
                if (contentArea.scrollTop > 200) {
                    backToTopBtn.classList.add('visible');
                } else {
                    backToTopBtn.classList.remove('visible');
                }
            }
        };
        contentArea.addEventListener('scroll', handleHeaderScroll);
        handleHeaderScroll();
    }
    if (backToTopBtn && contentArea) {
        backToTopBtn.addEventListener('click', () => {
            contentArea.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }

    // Add F1 key handler to show lists - use window level and capture phase
    // Handle both keydown and keyup to catch F1 reliably
    const handleF1 = (e) => {
        // Check for F1 key (keyCode 112 or key === 'F1')
        if (e.key === 'F1' || e.keyCode === 112 || (e.key === undefined && e.which === 112)) {
            e.preventDefault();
            e.stopPropagation();
            e.stopImmediatePropagation();
            
            // IMPORTANT: Don't close existing modals, just open the list modal
            // The list modal will be shown on top of any existing modal
            showListModal();
            
            return false;
        }
    };
    
    // Add multiple event listeners to catch F1 reliably
    // Use capture phase and make sure it runs before any other handlers
    window.addEventListener('keydown', handleF1, { capture: true, passive: false });
    document.addEventListener('keydown', handleF1, { capture: true, passive: false });
    
    // Also prevent F1 from opening browser help
    window.addEventListener('keyup', (e) => {
        if (e.key === 'F1' || e.keyCode === 112) {
            e.preventDefault();
            e.stopPropagation();
        }
    }, { capture: true, passive: false });
    
    // Test navigation after a short delay
    setTimeout(() => {
        console.log('Testing navigation setup...');
        const navItems = document.querySelectorAll('.nav-item');
        console.log('Navigation test - found items:', navItems.length);
        if (navItems.length === 0) {
            console.error('ERROR: No navigation items found! Check HTML structure.');
        } else {
            // Test click on first nav item
            console.log('Testing click on first nav item...');
            const firstNav = navItems[0];
            console.log('First nav item:', firstNav.dataset.tab);
            
            // Add a manual test function
            window.testNavigation = function() {
                console.log('Manual navigation test triggered');
                firstNav.click();
            };
            
            console.log('Navigation test complete. Try: testNavigation() in console');
        }
    }, 1000);
});

// ==================== NAVIGATION MANAGEMENT ====================

const PAGE_TITLES = {
    'dashboard': 'Business overview',
    'accounts': 'Chart of Accounts',
    'customers': 'Payor/PAYEE',
    'disbursement': 'Disbursement Book',
    'receipts': 'Receipts Book',
    'purchases': 'Purchases Book',
    'journal-book': 'Journal Book',
    'sales-book': 'Sales Book',
    'transactions': 'General Ledger',
    'reports': 'Reports',
    'import': 'Import Data',
    'company-management': 'Company Management',
    'users': 'User Management',
    'align-2307': 'BIR 2307 Alignment',
    'about': 'About'
};

function pathnameToTab() {
    const path = (window.location.pathname || '/').replace(/^\//, '').toLowerCase() || 'dashboard';
    const valid = ['dashboard', 'accounts', 'customers', 'disbursement', 'receipts', 'purchases', 'journal-book', 'sales-book', 'transactions', 'reports', 'import', 'company-management', 'users', 'align-2307', 'about'];
    return valid.includes(path) ? path : 'dashboard';
}

function switchToTab(tabName) {
    const item = document.querySelector(`.nav-item[data-tab="${tabName}"]`);
    if (!item) return;
    if (item.classList.contains('nav-dropdown-item')) {
        const dropdown = item.closest('.nav-dropdown');
        if (dropdown) dropdown.classList.add('active');
    }
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    item.classList.add('active');
    document.querySelectorAll('.page-content').forEach(content => content.classList.remove('active'));
    const targetPage = document.getElementById(tabName);
    if (targetPage) targetPage.classList.add('active');
    updatePageTitle(PAGE_TITLES[tabName] || tabName);
    switch (tabName) {
        case 'dashboard': loadDashboard(); break;
        case 'accounts': loadAccounts(); break;
        case 'customers': loadCustomers(); break;
        case 'disbursement': loadBookEntries('CV'); break;
        case 'receipts': loadBookEntries('OR'); break;
        case 'purchases': loadBookEntries('PO'); break;
        case 'journal-book': loadBookEntries('JV'); break;
        case 'sales-book': loadBookEntries('SI'); break;
        case 'transactions': loadTransactions(); break;
        case 'reports': if (typeof showReport === 'function') showReport(window._lastReportType || 'overview', window._lastReportParams); break;
        case 'import': setupImportForm(); break;
        case 'company-management': loadCompanyManagement(); break;
        case 'users': loadUsers(); break;
        case 'align-2307': loadAlign2307Page(); break;
        case 'about': loadAbout(); break;
    }
}

function setupNavigation() {
    console.log('Setting up navigation...');
    
    const dropdownToggle = document.querySelector('.nav-dropdown-toggle');
    if (dropdownToggle) {
        dropdownToggle.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const dropdown = dropdownToggle.closest('.nav-dropdown');
            dropdown?.classList.toggle('active');
        });
    }
    
    const navItems = document.querySelectorAll('.nav-item');
    console.log('Found nav items:', navItems.length);
    
    if (navItems.length === 0) {
        console.error('CRITICAL: No nav items found! Navigation will not work.');
        return;
    }
    
    navItems.forEach((item, index) => {
        if (item.classList.contains('nav-dropdown-toggle')) return;
        
        item.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const tabName = item.dataset.tab;
            if (!tabName) return;
            
            switchToTab(tabName);
            const path = tabName === 'dashboard' ? '/dashboard' : '/' + tabName;
            history.pushState({ tab: tabName }, '', path);
        });
    });
    
    const initialTab = pathnameToTab();
    switchToTab(initialTab);
    
    window.addEventListener('popstate', () => {
        switchToTab(pathnameToTab());
    });
    
    // Check user role and show/hide User Management menu
    checkUserRole();
    
    // Setup button handlers
    document.getElementById('btn-add-account')?.addEventListener('click', () => showAccountModal());
    document.getElementById('btn-add-customer')?.addEventListener('click', () => showCustomerModal());
    document.getElementById('btn-add-disbursement')?.addEventListener('click', () => showJournalModal(null, 'CV'));
    document.getElementById('btn-add-receipts')?.addEventListener('click', () => showJournalModal(null, 'OR'));
    document.getElementById('btn-add-purchases')?.addEventListener('click', () => showJournalModal(null, 'PO'));
    document.getElementById('btn-add-journal-book')?.addEventListener('click', () => showJournalModal(null, 'JV'));
    document.getElementById('btn-add-sales-book')?.addEventListener('click', () => showJournalModal(null, 'SI'));
    document.getElementById('btn-add-user')?.addEventListener('click', () => showUserModal());

    // Refresh current view when server says data changed (another user added/updated/imported) — push, no polling
    function refreshCurrentSection() {
        if (document.visibilityState !== 'visible') return;
        const activeTab = document.querySelector('.nav-item.active')?.dataset?.tab;
        if (!activeTab) return;
        switch (activeTab) {
            case 'dashboard': loadDashboard(); break;
            case 'accounts': loadAccounts(); break;
            case 'customers': loadCustomers(); break;
            case 'disbursement': loadBookEntries('CV'); break;
            case 'receipts': loadBookEntries('OR'); break;
            case 'purchases': loadBookEntries('PO'); break;
            case 'journal-book': loadBookEntries('JV'); break;
            case 'sales-book': loadBookEntries('SI'); break;
            case 'transactions': loadTransactions(); break;
            case 'reports': if (typeof showReport === 'function') showReport(window._lastReportType || 'overview', window._lastReportParams); break;
            case 'company-management': if (typeof loadCompanyManagement === 'function') loadCompanyManagement(); break;
            case 'users': if (typeof loadUsers === 'function') loadUsers(); break;
            case 'align-2307': if (typeof loadAlign2307Page === 'function') loadAlign2307Page(); break;
        }
    }
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') refreshCurrentSection();
    });
    // Server-Sent Events: server pushes "data_changed" when anyone creates/updates/deletes or imports
    (function connectSSE() {
        if (typeof EventSource === 'undefined') return;
        const es = new EventSource('/api/events');
        es.onmessage = function (e) {
            if (e.data === 'data_changed') refreshCurrentSection();
        };
        es.onerror = function () {
            es.close();
            setTimeout(connectSSE, 5000);
        };
    })();
}

// ==================== F1 LIST MODAL ====================

async function showListModal() {
    // Check if the list modal is already open - if so, close it
    const existingModal = document.getElementById('main-modal');
    if (existingModal && existingModal.style.display !== 'none') {
        const modalContent = document.getElementById('modal-container');
        const modalTitle = modalContent?.querySelector('h2')?.textContent || '';
        // Check if it's already the list modal
        if (modalTitle.includes('Lists (Press F1)')) {
            // Already showing list modal, close it
            closeModal();
            return;
        }
        // Another modal is open (like Journal Entries) - DON'T close it!
        // Instead, we'll create a separate overlay for the list modal
        // This way both modals can coexist
    }
    
    // Store the focused element before opening modal (it might change when modal opens)
    lastFocusedElement = document.activeElement;
    const activeElement = lastFocusedElement;
    let listType = 'all'; // Default: show all lists
    
    // Determine which list to show based on focused field
    if (activeElement) {
        if (activeElement.classList.contains('journal-account-code') || 
            activeElement.classList.contains('journal-account-name')) {
            listType = 'accounts';
        } else if (activeElement.id === 'payable-name') {
            listType = 'customers';
        } else if (activeElement.classList.contains('journal-subsidiary')) {
            listType = 'customers'; // Subsidiary field now uses customers
        }
    }
    
    try {
        let content = '';
        
        if (listType === 'accounts' || listType === 'all') {
            const accountsResponse = await fetch('/api/accounts');
            const accounts = await accountsResponse.json();
            
            content += `
                <div style="margin-bottom: 24px;">
                    <h3 style="margin-bottom: 12px; font-size: 18px; font-weight: 600;">Accounts (${accounts.length})</h3>
                    <div class="list-scroll" style="max-height: 400px; overflow-y: auto; border: 1px solid var(--border-color); border-radius: 6px; background: var(--bg-elevated);">
                        ${accounts.length === 0 ? 
                            '<p class="list-empty">No accounts found.</p>' : 
                            accounts.map(account => `
                                <div class="list-item" onclick="selectListItem('account', ${account.id}, '${escapeHtml(account.account_code || '')}', '${escapeHtml(account.name)}')" 
                                     style="padding: 12px 16px; margin: 0; border-bottom: 1px solid var(--border-color); cursor: pointer; background: var(--bg-primary); transition: all 0.2s; display: flex; align-items: center; gap: 12px;"
                                     onmouseover="this.style.background='var(--hover-bg)'; this.style.paddingLeft='20px';" 
                                     onmouseout="this.style.background='var(--bg-primary)'; this.style.paddingLeft='16px';">
                                    <div class="list-item-code" style="flex: 0 0 100px; font-weight: 600; font-size: 14px;">${escapeHtml(account.account_code || 'N/A')}</div>
                                    <div class="list-item-name" style="flex: 1; font-size: 14px;">${escapeHtml(account.name)}</div>
                                    <div class="list-item-meta" style="flex: 0 0 120px; font-size: 12px; text-align: right; text-transform: uppercase;">${account.type}</div>
                                </div>
                            `).join('')
                        }
                    </div>
                </div>
            `;
        }
        
        if (listType === 'customers' || listType === 'all') {
            const customersResponse = await fetch('/api/customers');
            const customers = await customersResponse.json();
            
            content += `
                <div style="margin-bottom: 24px;">
                    <h3 style="margin-bottom: 12px; font-size: 18px; font-weight: 600;">Payor/PAYEE (${customers.length})</h3>
                    <div class="list-scroll" style="max-height: 400px; overflow-y: auto; border: 1px solid var(--border-color); border-radius: 6px; background: var(--bg-elevated);">
                        ${customers.length === 0 ? 
                            '<p class="list-empty">No payors/payees found.</p>' : 
                            customers.map(customer => {
                                const customerData = JSON.stringify(customer).replace(/"/g, '&quot;');
                                return `
                                <div class="list-item" 
                                     data-customer-id="${customer.id}"
                                     data-customer-code="${escapeHtml(customer.code || '')}"
                                     data-customer-name="${escapeHtml(customer.name)}"
                                     data-customer-data="${customerData}"
                                     onclick="selectCustomerFromList(this)" 
                                     style="padding: 12px 16px; margin: 0; border-bottom: 1px solid var(--border-color); cursor: pointer; background: var(--bg-primary); transition: all 0.2s; display: flex; align-items: center; gap: 12px;"
                                     onmouseover="this.style.background='var(--hover-bg)'; this.style.paddingLeft='20px';" 
                                     onmouseout="this.style.background='var(--bg-primary)'; this.style.paddingLeft='16px';">
                                    <div class="list-item-code" style="flex: 0 0 100px; font-weight: 600; font-size: 14px;">${escapeHtml(customer.code || 'N/A')}</div>
                                    <div class="list-item-name" style="flex: 1; font-size: 14px;">${escapeHtml(customer.name)}</div>
                                    ${customer.email ? `<div class="list-item-meta" style="flex: 0 0 200px; font-size: 12px; text-align: right; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${escapeHtml(customer.email)}</div>` : '<div style="flex: 0 0 200px;"></div>'}
                                </div>
                            `;
                            }).join('')
                        }
                    </div>
                </div>
            `;
        }
        
        // Subsidiaries removed - now using customers for subsidiary field
        
        const modalContent = `
            <div class="list-modal-panel">
                <p class="list-hint">Press F1 to show this list. Click on an item to select it.</p>
                ${content}
                <div class="list-actions" style="margin-top: 24px; display: flex; justify-content: flex-end; padding-top: 16px; border-top: 2px solid var(--border-color);">
                    <button type="button" class="btn btn-secondary" onclick="closeListModal()" style="padding: 10px 24px; font-size: 14px; font-weight: 500;">Close</button>
                </div>
            </div>
        `;
        
        // Check if another modal is open - if so, create a separate overlay
        const existingModal = document.getElementById('main-modal');
        if (existingModal && existingModal.style.display !== 'none') {
            // Check if it's already the list modal
            const modalTitle = document.getElementById('modal-container')?.querySelector('h2')?.textContent || '';
            if (modalTitle.includes('Lists (Press F1)')) {
                // Already showing list modal, close it
                closeListModal();
                return;
            }
            // Create a separate modal overlay for the list (higher z-index)
            createListModalOverlay('Lists (Press F1)', modalContent);
        } else {
            // No other modal open, use normal modal
            // Create modal without X button (we have Close button at bottom)
            const container = document.getElementById('modal-container');
            container.innerHTML = `
                <div class="modal" id="main-modal">
                    <div class="modal-content" style="padding: 24px; max-width: 950px; width: 90vw;">
                        <h2 style="margin-top: 0; margin-bottom: 20px; font-size: 20px; font-weight: 600;">Lists (Press F1)</h2>
                        ${modalContent}
                    </div>
                </div>
            `;
            document.getElementById('main-modal').style.display = 'block';
        }
    } catch (error) {
        console.error('Error loading lists:', error);
        alert('Error loading lists. Please try again.');
    }
}

function selectListItem(type, id, code, name) {
    // Store the active element BEFORE any operations (modal might change focus)
    // Try to get it from the modal's data attribute if available, otherwise use document.activeElement
    let activeElement = document.activeElement;
    
    // If activeElement is not a valid input, try to find the last focused element
    if (!activeElement || (!activeElement.classList && !activeElement.id)) {
        // Try to get from a stored reference or find by common IDs/classes
        activeElement = document.getElementById('payable-name') || 
                       document.querySelector('.journal-subsidiary:focus') ||
                       document.querySelector('.journal-account-code:focus') ||
                       document.querySelector('.journal-account-name:focus');
    }
    
    if (!activeElement) {
        closeListModal();
        return;
    }
    
    // Fill the appropriate field based on type and active element
    if (type === 'account') {
        let codeInput, nameInput, row;
        
        if (activeElement.classList.contains('journal-account-code')) {
            // Code field is focused
            codeInput = activeElement;
            row = codeInput.closest('tr');
            nameInput = row?.querySelector('.journal-account-name');
        } else if (activeElement.classList.contains('journal-account-name')) {
            // Name field is focused
            nameInput = activeElement;
            row = nameInput.closest('tr');
            codeInput = row?.querySelector('.journal-account-code');
        } else {
            // Neither field is focused, find the first empty code field
            codeInput = document.querySelector('.journal-account-code:not([data-account-id]), .journal-account-code[data-account-id=""]');
            if (codeInput) {
                row = codeInput.closest('tr');
                nameInput = row?.querySelector('.journal-account-name');
            }
        }
        
        // Fill both fields if we found them
        if (codeInput && nameInput && row) {
            // Fill code field
            codeInput.value = code;
            codeInput.setAttribute('data-account-id', id);
            
            // Fill name field
            nameInput.value = name;
            
            // Show/hide subsidiary column based on guide setting
            updateSubsidiaryColumnVisibility(row, code);
            
            // Ensure subsidiary field is properly initialized
            const subsidiaryInput = row.querySelector('.journal-subsidiary');
            if (subsidiaryInput && isSubsidiaryGuideEnabled(code)) {
                subsidiaryInput.value = '';
                subsidiaryInput.disabled = false;
                subsidiaryInput.placeholder = '';
                subsidiaryInput.style.color = '';
                subsidiaryInput.style.backgroundColor = '';
                subsidiaryInput.style.fontStyle = '';
            }
            
            // Load subsidiaries for this account
            loadSubsidiariesForAccount(row, code).then(() => {
                // Subsidiaries are now loaded and cached
            });
            
            // Trigger input event on code field to ensure all handlers run
            const event = new Event('input', { bubbles: true, cancelable: true });
            codeInput.dispatchEvent(event);
            // Run only the tax part for this account (WHT only when picking %, Input Tax only when picking 10304)
            runTaxAutoComputeOnBlur(null, code);
        }
    } else if (type === 'customer') {
        // Check if payable-name field or subsidiary field
        if (activeElement.id === 'payable-name') {
            activeElement.value = name;
            // Trigger input event to handle customer selection and auto-population
            const event = new Event('input', { bubbles: true, cancelable: true });
            activeElement.dispatchEvent(event);
            
            // Also try calling the handler directly if it exists
            if (typeof handlePayableNameInput === 'function') {
                handlePayableNameInput(activeElement);
            }
        } else if (activeElement.classList.contains('journal-subsidiary')) {
            // Subsidiary field uses customer name
            activeElement.value = name;
            // Trigger input event
            const event = new Event('input', { bubbles: true, cancelable: true });
            activeElement.dispatchEvent(event);
        } else {
            // If neither field is focused, try to find and fill the payable-name field
            const payableField = document.getElementById('payable-name');
            if (payableField) {
                payableField.value = name;
                const event = new Event('input', { bubbles: true, cancelable: true });
                payableField.dispatchEvent(event);
                if (typeof handlePayableNameInput === 'function') {
                    handlePayableNameInput(payableField);
                }
                activeElement = payableField; // Update activeElement for focus return
            }
        }
    }
    
    closeListModal();
    
    // Return focus to the field after a short delay
    setTimeout(() => {
        if (activeElement && document.body.contains(activeElement)) {
            activeElement.focus();
        }
    }, 200);
}

// Helper function to select customer from F1 list - preserves the focused element
function selectCustomerFromList(element) {
    // Get customer data from the clicked element's data attributes
    const customerId = element.getAttribute('data-customer-id');
    const customerCode = element.getAttribute('data-customer-code');
    const customerName = element.getAttribute('data-customer-name');
    const customerDataStr = element.getAttribute('data-customer-data');
    
    // Parse customer data
    let customerData = null;
    if (customerDataStr) {
        try {
            customerData = JSON.parse(customerDataStr.replace(/&quot;/g, '"'));
        } catch (e) {
            console.warn('Could not parse customer data:', e);
            // Create minimal customer object
            customerData = {
                id: parseInt(customerId),
                code: customerCode,
                name: customerName
            };
        }
    } else {
        customerData = {
            id: parseInt(customerId),
            code: customerCode,
            name: customerName
        };
    }
    
    // Use the stored focused element from when modal was opened
    let targetField = lastFocusedElement;
    
    // Validate and find the correct target field
    if (!targetField || 
        (targetField.id !== 'payable-name' && !targetField.classList.contains('journal-subsidiary'))) {
        // Try to find the correct field based on what was focused
        if (lastFocusedElement) {
            if (lastFocusedElement.id === 'payable-name') {
                targetField = document.getElementById('payable-name');
            } else if (lastFocusedElement.classList && lastFocusedElement.classList.contains('journal-subsidiary')) {
                targetField = lastFocusedElement;
            }
        }
        
        // Fallback: find by common selectors
        if (!targetField) {
            targetField = document.getElementById('payable-name') || 
                         document.querySelector('.journal-subsidiary:not([disabled])');
        }
    }
    
    if (!targetField) {
        console.warn('Could not find target field for customer selection');
        closeListModal();
        return;
    }
    
    // Hide suggestions immediately before filling
    const suggestionsDiv = targetField.nextElementSibling;
    if (suggestionsDiv && suggestionsDiv.classList.contains('autocomplete-suggestions')) {
        suggestionsDiv.style.display = 'none';
    }
    
    // Mark that we're setting from F1 list to prevent suggestions from showing
    targetField.setAttribute('data-from-f1-list', 'true');
    
    // Fill the target field with customer name
    targetField.value = customerName;
    
    // Close modal first to avoid focus issues
    closeListModal();
    
    // Wait a bit for modal to close, then trigger events
    setTimeout(() => {
        // Hide suggestions again to be sure
        if (suggestionsDiv && suggestionsDiv.classList.contains('autocomplete-suggestions')) {
            suggestionsDiv.style.display = 'none';
        }
        
        // If it's the payable-name field, call the handler with customer data
        if (targetField.id === 'payable-name') {
            // Set the value again to ensure it's there
            targetField.value = customerName;
            
            // Call the handler directly - this should trigger auto-population
            // The data-from-f1-list attribute will prevent suggestions from showing
            if (typeof handlePayableNameInput === 'function') {
                handlePayableNameInput(targetField);
            }
            
            // Also call handleCustomerSelectedForVoucher with customer data for auto-population
            if (customerData && typeof handleCustomerSelectedForVoucher === 'function') {
                handleCustomerSelectedForVoucher(customerData);
            }
        } else if (targetField.classList.contains('journal-subsidiary')) {
            // For subsidiary field, just set value
            targetField.value = customerName;
            // The data-from-f1-list attribute will prevent suggestions
        }
        
        // Remove the flag after a delay
        setTimeout(() => {
            targetField.removeAttribute('data-from-f1-list');
        }, 300);
        
        // Return focus to the field
        if (targetField && document.body.contains(targetField)) {
            targetField.focus();
        }
    }, 150);
}

async function checkUserRole() {
    try {
        const response = await fetch('/api/current-user');
        if (response.ok) {
            const user = await response.json();
            if (user.role === 'MANAGER') {
                document.getElementById('nav-users').style.display = 'block';
                document.getElementById('nav-company-management').style.display = 'block';
            }
            const manageBtn = document.getElementById('btn-manage-company');
            if (manageBtn) manageBtn.style.display = (user.role === 'MANAGER') ? '' : 'none';
            // Update header with user info
            updateUserHeader(user);
        }
    } catch (error) {
        console.error('Error checking user role:', error);
        window.location.href = '/login';
    }
}

function updateUserHeader(user) {
    const headerRight = document.querySelector('.header-right');
    if (headerRight && !document.getElementById('user-info')) {
        const userInfo = document.createElement('div');
        userInfo.id = 'user-info';
        userInfo.className = 'header-user-block';
        userInfo.style.display = 'flex';
        userInfo.style.alignItems = 'center';
        userInfo.style.gap = '12px';
        userInfo.innerHTML = `
            <span class="header-user-name">${user.full_name || user.username}</span>
            <span class="header-user-role">(${user.role})</span>
            <button class="btn btn-logout" onclick="logout()">Logout</button>
        `;
        headerRight.appendChild(userInfo);
    }
}

async function logout() {
    if (!confirm('Are you sure you want to logout?')) {
        return;
    }
    try {
        const response = await fetch('/api/logout', { method: 'POST' });
        if (response.ok) {
            window.location.href = '/login';
        }
    } catch (error) {
        console.error('Error logging out:', error);
        window.location.href = '/login';
    }
}

function updatePageTitle(title) {
    const titleEl = document.querySelector('.page-title');
    if (titleEl) {
        titleEl.textContent = title;
    }
}

// ==================== COMPANY SWITCHER ====================

/** Display name for header/print: German Motors → "888 GERMAN MOTORS, INC." */
function getCompanyDisplayName(name) {
    if (!name || typeof name !== 'string') return '';
    if (name.toUpperCase().includes('GERMAN MOTORS')) return '888 GERMAN MOTORS, INC.';
    return name.toUpperCase();
}

async function loadCompaniesDropdown() {
    try {
        const response = await fetch('/api/companies');
        if (!response.ok) return;
        const companies = await response.json();
        const select = document.getElementById('company-select');
        if (!select) return;
        select.innerHTML = companies.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
    } catch (e) {
        console.error('Error loading companies:', e);
    }
}

async function loadCurrentCompanyAndUpdateHeader() {
    try {
        const response = await fetch('/api/company/current');
        if (!response.ok) return;
        const data = await response.json();
        lastDashboardPayload = data;
        const select = document.getElementById('company-select');
        const nameEl = document.querySelector('.company-name');
        if (select) select.value = String(data.id);
        if (nameEl) nameEl.textContent = getCompanyDisplayName(data.name);
        applySidebarTheme(data.id);
    } catch (e) {
        console.error('Error loading current company:', e);
    }
}

function updateHeaderCompanyName(name) {
    const nameEl = document.querySelector('.company-name');
    if (nameEl) nameEl.textContent = getCompanyDisplayName(name);
}

function openCompanyManagementPage() {
    switchToTab('company-management');
    history.pushState({ tab: 'company-management' }, '', '/company-management');
}

// Backward-compat: older header button used this name
function showManageCompanyModal() {
    openCompanyManagementPage();
}

async function loadCompanyManagement() {
    const nameEl = document.getElementById('cm-name');
    if (!nameEl) return; // not on the main app shell

    try {
        const res = await fetch('/api/company/details');
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            alert(err.error || 'Failed to load company details');
            return;
        }
        const data = await res.json();

        const DEFAULT_AUTH = {
            name: 'RONALD C. VERCASA',
            position: 'ACCOUTING OFFICER',
            tin: '127 162 148 000'
        };

        document.getElementById('cm-name').value = data.name || '';
        document.getElementById('cm-address').value = data.address || '';
        document.getElementById('cm-tin').value = data.tin || '';
        document.getElementById('cm-zip').value = data.zip_code || '';
        document.getElementById('cm-auth-name').value = data.authorized_representative || DEFAULT_AUTH.name;
        document.getElementById('cm-auth-position').value = data.authorized_representative_position || DEFAULT_AUTH.position;
        document.getElementById('cm-auth-tin').value = data.authorized_representative_tin || DEFAULT_AUTH.tin;
    } catch (e) {
        console.error('Error loading company management:', e);
        alert('Failed to load company details');
    }
}

async function saveCompanyManagement() {
    const nameEl = document.getElementById('cm-name');
    if (!nameEl) return;

    const payload = {
        name: (document.getElementById('cm-name').value || '').trim(),
        address: (document.getElementById('cm-address').value || '').trim(),
        tin: (document.getElementById('cm-tin').value || '').trim(),
        zip_code: (document.getElementById('cm-zip').value || '').trim(),
        authorized_representative: (document.getElementById('cm-auth-name').value || '').trim(),
        authorized_representative_position: (document.getElementById('cm-auth-position').value || '').trim(),
        authorized_representative_tin: (document.getElementById('cm-auth-tin').value || '').trim()
    };

    if (!payload.name) {
        alert('Company Name is required');
        return;
    }

    try {
        const res = await fetch('/api/company/details', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            alert(err.error || 'Failed to save company details');
            return;
        }

        // Keep header and dropdown in sync with the new name
        updateHeaderCompanyName(payload.name);
        await loadCompaniesDropdown();

        alert('Company details saved.');
    } catch (e) {
        console.error('Error saving company management:', e);
        alert('Failed to save company details');
    }
}

function switchToCompanyAndClose(companyId) {
    fetch('/api/company', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ company_id: companyId })
    })
        .then(r => r.ok ? r.json() : Promise.reject())
        .then(() => {
            closeModal();
            loadCurrentCompanyAndUpdateHeader();
            const activeTab = document.querySelector('.nav-item.active')?.dataset?.tab;
            if (activeTab === 'dashboard') loadDashboard();
            else if (activeTab) switchToTab(activeTab);
        })
        .catch(err => console.error('Switch company failed:', err));
}

function applySidebarTheme(companyId) {
    const app = document.querySelector('.app-container');
    if (!app) return;
    app.classList.remove('company-theme-1', 'company-theme-2', 'company-theme-3');
    const id = parseInt(companyId, 10);
    if (id >= 1 && id <= 3) {
        app.classList.add('company-theme-' + id);
    } else {
        app.classList.add('company-theme-1');
    }
}

async function onCompanyChange() {
    const select = document.getElementById('company-select');
    if (!select) return;
    const companyId = select.value;
    if (!companyId) return;
    try {
        const response = await fetch('/api/company', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ company_id: parseInt(companyId, 10) })
        });
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            alert(err.error || 'Failed to switch company');
            return;
        }
        const data = await response.json();
        updateHeaderCompanyName(data.name);
        applySidebarTheme(data.id);
        const activeTab = document.querySelector('.nav-item.active')?.dataset?.tab;
        if (activeTab) {
            switch (activeTab) {
                case 'dashboard': loadDashboard(); break;
                case 'accounts': loadAccounts(); break;
                case 'customers': loadCustomers(); break;
                case 'disbursement': loadBookEntries('CV'); break;
                case 'receipts': loadBookEntries('OR'); break;
                case 'purchases': loadBookEntries('PO'); break;
                case 'journal-book': loadBookEntries('JV'); break;
                case 'sales-book': loadBookEntries('SI'); break;
                case 'transactions': loadTransactions(); break;
                case 'company-management': loadCompanyManagement(); break;
                default: loadDashboard();
            }
        }
    } catch (e) {
        console.error('Error switching company:', e);
        alert('Failed to switch company');
    }
}

// ==================== DASHBOARD ====================

function destroyDashboardCharts() {
    dashboardChartInstances.forEach(ch => {
        try {
            ch?.destroy();
        } catch (err) {
            console.warn('Unable to destroy dashboard chart', err);
        }
    });
    dashboardChartInstances = [];
}

function renderDashboardChart(canvasId, config) {
    if (typeof Chart === 'undefined') return null;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const ctx = canvas.getContext('2d');
    const chart = new Chart(ctx, config);
    dashboardChartInstances.push(chart);
    return chart;
}

function iconHtml(name, extra = '') {
    const classes = ['fa-solid', `fa-${name}`];
    if (extra) classes.push(extra);
    return `<i class="${classes.join(' ')}"></i>`;
}

async function loadDashboard() {
    const setText = (id, value) => {
        const el = document.getElementById(id);
        if (el) el.textContent = value;
    };
    try {
        destroyDashboardCharts();
        const response = await fetch('/api/dashboard');
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        const data = await response.json();
        const balances = data.balances || {};
        const accounts = data.accounts || {};
        const cashBalance = balances.cash_balance || 0;
        const totalIncome = balances.total_income || 0;
        const totalExpenses = balances.total_expenses || 0;
        const netIncome = balances.net_income ?? (totalIncome - totalExpenses);
        const totalAssets = balances.total_assets || 0;
        const totalLiabilities = balances.total_liabilities || 0;
        const netWorth = balances.net_worth ?? (totalAssets - totalLiabilities);
        const accountCount = Object.values(accounts).reduce((sum, count) => sum + (count || 0), 0);
        const liabilityRatio = totalAssets ? (Math.abs(totalLiabilities) / Math.max(Math.abs(totalAssets), 1)) * 100 : 0;
        const expenseRatio = totalIncome ? (Math.abs(totalExpenses) / Math.max(Math.abs(totalIncome), 1)) * 100 : 0;
        const netMargin = totalIncome ? (netIncome / Math.max(totalIncome, 1)) * 100 : 0;

        setText('kpi-cash', formatCurrency(cashBalance));
        setText('kpi-net-income', formatCurrency(netIncome));
        setText('kpi-expenses', formatCurrency(totalExpenses));
        setText('kpi-net-worth', formatCurrency(netWorth));
        setText('kpi-liability-ratio', `${liabilityRatio.toFixed(1)}%`);
        setText('kpi-account-count', accountCount);
        setText('kpi-expense-ratio', `${expenseRatio.toFixed(1)}% of income`);
        setText('kpi-net-margin', `${netMargin.toFixed(1)}% margin`);

        const cashNote = document.getElementById('kpi-cash-note');
        if (cashNote) {
            cashNote.textContent = cashBalance >= 0 ? 'Available to spend' : 'Overdrawn';
            cashNote.classList.toggle('text-negative', cashBalance < 0);
        }

        setText('mix-assets', accounts.assets || 0);
        setText('mix-liabilities', accounts.liabilities || 0);
        setText('mix-equity', accounts.equity || 0);
        setText('mix-income', accounts.income || 0);
        setText('mix-expense', accounts.expense || 0);

        const txnBody = document.getElementById('recent-transactions-body');
        if (txnBody) {
            const recentRows = (data.recent_transactions || []).map(txn => {
                const amountValue = Number(txn.amount || 0);
                const directionIcon = amountValue >= 0 ? 'arrow-trend-up' : 'arrow-trend-down';
                const amountClass = amountValue >= 0 ? 'positive' : 'negative';
                return `
                    <tr>
                        <td>${txn.date ? formatDate(txn.date) : '—'}</td>
                        <td>${escapeHtml(txn.reference || `TX-${txn.id}`)}</td>
                        <td>${escapeHtml(txn.description || 'No description')}</td>
                        <td class="amount ${amountClass}">${iconHtml(directionIcon)}${formatCurrency(amountValue)}</td>
                    </tr>
                `;
            }).join('');
            txnBody.innerHTML = recentRows || '<tr><td colspan="4" class="empty-row">No transactions yet</td></tr>';
        }

        renderDashboardChart('chart-assets-liabilities', {
            type: 'doughnut',
            data: {
                labels: ['Assets', 'Liabilities', 'Net worth'],
                datasets: [{
                    data: [Math.abs(totalAssets), Math.abs(totalLiabilities), Math.abs(netWorth)],
                    backgroundColor: ['#2563eb', '#f97316', '#10b981']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { position: 'bottom' } }
            }
        });

        renderDashboardChart('chart-income-expense', {
            type: 'bar',
            data: {
                labels: ['Income', 'Expenses'],
                datasets: [{
                    label: 'Amount',
                    data: [totalIncome, totalExpenses],
                    backgroundColor: ['#22c55e', '#ef4444']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: { callback: value => formatCurrency(value) }
                    }
                }
            }
        });
    } catch (error) {
        console.error('Error loading dashboard:', error);
        destroyDashboardCharts();
        const fallbackIds = [
            'kpi-cash', 'kpi-net-income', 'kpi-expenses', 'kpi-net-worth',
            'kpi-liability-ratio', 'kpi-account-count', 'kpi-expense-ratio', 'kpi-net-margin'
        ];
        fallbackIds.forEach(id => setText(id, id.includes('ratio') || id.includes('margin') ? '0%' : '₱0.00'));
        const txnBody = document.getElementById('recent-transactions-body');
        if (txnBody) {
            txnBody.innerHTML = '<tr><td colspan="4" class="empty-row">Unable to load transactions</td></tr>';
        }
    }
}

window.exportDashboardSnapshot = function() {
    if (!lastDashboardPayload) {
        alert('Load the dashboard first to capture a snapshot.');
        return;
    }
    const blob = new Blob([JSON.stringify(lastDashboardPayload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `dashboard-snapshot-${Date.now()}.json`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
};

// ==================== ACCOUNTS ====================

async function loadAccounts() {
    try {
        const response = await fetch('/api/accounts');
        currentAccounts = await response.json();
        
        const container = document.getElementById('accounts-list');
        container.innerHTML = '';
        
        if (currentAccounts.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No accounts yet.</p>';
            return;
        }
        
        // Create table structure
        const table = document.createElement('table');
        table.className = 'accounts-table';
        table.innerHTML = `
            <thead>
                <tr>
                    <th>CODE</th>
                    <th>ACCOUNT</th>
                    <th>FS ACCOUNT</th>
                    <th>ACCOUNT CLASSIFICATION</th>
                    <th>ACCOUNT GROUP</th>
                    <th>TYPE</th>
                    <th>BALANCE</th>
                    <th>SUBSIDIARY</th>
                    <th>ACTIONS</th>
                </tr>
            </thead>
            <tbody>
                ${currentAccounts.map(account => `
                    <tr data-account-id="${account.id}">
                        <td class="editable-cell" data-field="account_code" contenteditable="true">${escapeHtml(account.account_code || '')}</td>
                        <td class="editable-cell" data-field="name" contenteditable="true">${escapeHtml(account.name)}</td>
                        <td>BALANCE SHEET</td>
                        <td>${getAccountClassification(account.type)}</td>
                        <td>${getAccountGroup(account.type)}</td>
                        <td class="editable-type-cell" data-field="type" data-account-id="${account.id}">
                            <select class="type-select" data-original-type="${escapeHtml(account.type || 'Asset')}" onchange="handleAccountTypeChange(${account.id}, this.value, this)">
                                <option value="Asset" ${account.type === 'Asset' ? 'selected' : ''}>Asset</option>
                                <option value="Liability" ${account.type === 'Liability' ? 'selected' : ''}>Liability</option>
                                <option value="Equity" ${account.type === 'Equity' ? 'selected' : ''}>Equity</option>
                                <option value="Income" ${account.type === 'Income' ? 'selected' : ''}>Income</option>
                                <option value="Expense" ${account.type === 'Expense' ? 'selected' : ''}>Expense</option>
                            </select>
                        </td>
                        <td class="normal-balance-cell">${getNormalBalance(account.type)}</td>
                        <td>
                            <button class="btn ${isSubsidiaryGuideEnabled(account.account_code) ? 'btn-success' : 'btn-danger'} btn-sm toggle-subsidiary" 
                                    onclick="toggleSubsidiaryGuide('${escapeHtml(account.account_code)}')" 
                                    title="${isSubsidiaryGuideEnabled(account.account_code) ? 'Subsidiary guide ON' : 'Subsidiary guide OFF'}">
                                ${isSubsidiaryGuideEnabled(account.account_code) ? 'ON' : 'OFF'}
                            </button>
                        </td>
                        <td>
                            <button class="btn btn-danger btn-sm" onclick="deleteAccount(${account.id})" title="Delete Account">Del</button>
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        `;
        
        container.appendChild(table);
        
        // Add event listeners for editable cells
        const editableCells = table.querySelectorAll('.editable-cell');
        editableCells.forEach(cell => {
            cell.addEventListener('blur', handleAccountCellEdit);
            cell.addEventListener('keydown', (e) => {
                if (e.key === 'Enter') {
                    e.preventDefault();
                    cell.blur();
                }
            });
        });
    } catch (error) {
        console.error('Error loading accounts:', error);
        alert('Error loading accounts');
    }
}

function getAccountClassification(type) {
    const classifications = {
        'Asset': 'Current Asset',
        'Liability': 'Current Liabilities', 
        'Equity': 'Equity',
        'Income': 'Revenue',
        'Expense': 'Operating Expenses'
    };
    return classifications[type] || type;
}

function getAccountGroup(type) {
    const groups = {
        'Asset': '1. Cash and Cash Equivalents',
        'Liability': '7. Trade and Other Payables',
        'Equity': '8. Equity',
        'Income': '9. Revenue',
        'Expense': '10. Operating Expenses'
    };
    return groups[type] || type;
}

function getNormalBalance(type) {
    const normalBalances = {
        'Asset': 'DEBIT',
        'Expense': 'DEBIT',
        'Liability': 'CREDIT',
        'Equity': 'CREDIT',
        'Income': 'CREDIT'
    };
    return normalBalances[type] || 'DEBIT';
}

async function handleAccountCellEdit(event) {
    const cell = event.target;
    const row = cell.closest('tr');
    const accountId = parseInt(row.dataset.accountId);
    const field = cell.dataset.field;
    const newValue = cell.textContent.trim();
    const originalValue = cell.dataset.originalValue || cell.textContent.trim();
    
    // If value hasn't changed, do nothing
    if (newValue === originalValue) {
        return;
    }
    
    // Store original value for comparison
    if (!cell.dataset.originalValue) {
        cell.dataset.originalValue = originalValue;
    }
    
    try {
        const updateData = { [field]: newValue };
        
        const response = await fetch(`/api/accounts/${accountId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(updateData)
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to update account');
        }
        
        const updatedAccount = await response.json();
        
        // Update the original value
        cell.dataset.originalValue = newValue;
        
        // If type was changed, update derived fields
        if (field === 'type') {
            const rowCells = row.querySelectorAll('td');
            // Update ACCOUNT CLASSIFICATION (index 3)
            rowCells[3].textContent = getAccountClassification(updatedAccount.type);
            // Update ACCOUNT GROUP (index 4)
            rowCells[4].textContent = getAccountGroup(updatedAccount.type);
            // Update NORMAL BALANCE (index 6)
            rowCells[6].textContent = getNormalBalance(updatedAccount.type);
        }
        
        // If account_code was changed, update subsidiary guide button
        if (field === 'account_code') {
            const toggleBtn = row.querySelector('.toggle-subsidiary');
            if (toggleBtn) {
                const isEnabled = isSubsidiaryGuideEnabled(newValue);
                toggleBtn.className = `btn ${isEnabled ? 'btn-success' : 'btn-secondary'} btn-sm toggle-subsidiary`;
                toggleBtn.textContent = isEnabled ? 'ON' : 'OFF';
                toggleBtn.onclick = () => toggleSubsidiaryGuide(newValue);
            }
        }
        
        // Update currentAccounts array
        const accountIndex = currentAccounts.findIndex(a => a.id === accountId);
        if (accountIndex !== -1) {
            currentAccounts[accountIndex] = { ...currentAccounts[accountIndex], ...updateData };
        }
        
        // Visual feedback
        cell.style.backgroundColor = '#d1fae5';
        setTimeout(() => {
            cell.style.backgroundColor = '';
        }, 500);
        
    } catch (error) {
        console.error('Error updating account:', error);
        alert(`Error updating account: ${error.message}`);
        // Revert to original value
        cell.textContent = originalValue;
    }
}

async function handleAccountTypeChange(accountId, newType, selectElement) {
    const row = selectElement.closest('tr');
    const originalType = selectElement.dataset.originalType || selectElement.value;
    
    // Store original type
    if (!selectElement.dataset.originalType) {
        selectElement.dataset.originalType = originalType;
    }
    
    // If type hasn't changed, do nothing
    if (newType === originalType) {
        return;
    }
    
    try {
        const response = await fetch(`/api/accounts/${accountId}`, {
            method: 'PUT',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ type: newType })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Failed to update account type');
        }
        
        const updatedAccount = await response.json();
        
        // Update the original type
        selectElement.dataset.originalType = newType;
        
        // Update derived fields
        const rowCells = row.querySelectorAll('td');
        // Update ACCOUNT CLASSIFICATION (index 3)
        rowCells[3].textContent = getAccountClassification(updatedAccount.type);
        // Update ACCOUNT GROUP (index 4)
        rowCells[4].textContent = getAccountGroup(updatedAccount.type);
        // Update NORMAL BALANCE (index 6)
        rowCells[6].textContent = getNormalBalance(updatedAccount.type);
        
        // Update currentAccounts array
        const accountIndex = currentAccounts.findIndex(a => a.id === accountId);
        if (accountIndex !== -1) {
            currentAccounts[accountIndex].type = newType;
        }
        
        // Visual feedback
        selectElement.style.backgroundColor = '#d1fae5';
        setTimeout(() => {
            selectElement.style.backgroundColor = '';
        }, 500);
        
    } catch (error) {
        console.error('Error updating account type:', error);
        alert(`Error updating account type: ${error.message}`);
        // Revert to original type
        selectElement.value = originalType;
    }
}

function isSubsidiaryGuideEnabled(accountCode) {
    if (!accountCode) return false;
    const subsidiaryGuides = JSON.parse(localStorage.getItem('subsidiaryGuides') || '{}');
    return subsidiaryGuides[accountCode] === true;
}

function toggleSubsidiaryGuide(accountCode) {
    if (!accountCode) return;
    
    const subsidiaryGuides = JSON.parse(localStorage.getItem('subsidiaryGuides') || '{}');
    subsidiaryGuides[accountCode] = !subsidiaryGuides[accountCode];
    localStorage.setItem('subsidiaryGuides', JSON.stringify(subsidiaryGuides));
    
    // Reload accounts to update the display
    loadAccounts();
}

function showAccountModal() {
    const modal = createModal('Add Account', `
        <form id="form-account">
            <div class="form-group">
                <label>Account Code:</label>
                <input type="text" id="account-code" placeholder="e.g., 1000">
            </div>
            <div class="form-group">
                <label>Account Name:</label>
                <input type="text" id="account-name" required>
            </div>
            <div class="form-group">
                <label>Account Type:</label>
                <select id="account-type" required>
                    <option value="">Select...</option>
                    <option value="Asset">Asset</option>
                    <option value="Liability">Liability</option>
                    <option value="Equity">Equity</option>
                    <option value="Income">Income</option>
                    <option value="Expense">Expense</option>
                </select>
            </div>
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">Create</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
            </div>
        </form>
    `);
    
    document.getElementById('form-account').addEventListener('submit', async (e) => {
        e.preventDefault();
        const data = {
            account_code: document.getElementById('account-code').value,
            name: document.getElementById('account-name').value,
            type: document.getElementById('account-type').value
        };
        
        try {
            const response = await fetch('/api/accounts', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            
            if (response.ok) {
                closeModal();
                loadAccounts();
                loadDashboard();
                alert('Account created!');
            } else {
                const error = await response.json();
                alert('Error: ' + error.error);
            }
        } catch (error) {
            alert('Error creating account');
        }
    });
}

async function deleteAccount(id) {
    if (!confirm('Delete this account?')) return;
    try {
        const response = await fetch(`/api/accounts/${id}`, { method: 'DELETE' });
        if (response.ok) {
            loadAccounts();
            loadDashboard();
            alert('Account deleted!');
        } else {
            const error = await response.json();
            alert('Error: ' + error.error);
        }
    } catch (error) {
        alert('Error deleting account');
    }
}

async function deleteAllAccounts() {
    if (!confirm('WARNING: This will delete ALL accounts from the Chart of Accounts!\n\nThis cannot be undone. Are you absolutely sure?')) {
        return;
    }
    
    if (!confirm('Are you REALLY sure? This will delete everything in the Chart of Accounts!')) {
        return;
    }
    
    try {
        const response = await fetch('/api/accounts/delete-all', { method: 'DELETE' });
        const data = await response.json();
        
        if (response.ok) {
            loadAccounts();
            loadDashboard();
            alert('All accounts deleted successfully!');
        } else {
            alert('Error: ' + data.error);
        }
    } catch (error) {
        alert('Error deleting accounts: ' + error.message);
    }
}

// ==================== CUSTOMERS ====================

async function loadCustomers() {
    const container = document.getElementById('customers-list');
    if (!container) return;
    container.innerHTML = '<p style="text-align: center; color: var(--text-muted); padding: 24px;">Loading…</p>';

    try {
        const response = await fetch('/api/customers');
        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            const msg = (data && data.error) ? data.error : (response.status === 401 ? 'Please sign in.' : 'Unable to load payors/payees.');
            container.innerHTML = `<p style="text-align: center; color: var(--danger); padding: 40px;">${escapeHtml(msg)}</p>`;
            currentCustomers = [];
            return;
        }

        currentCustomers = Array.isArray(data) ? data : [];
        
        if (currentCustomers.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No payors/payees yet. Click "+ Add Payor/PAYEE" to add one.</p>';
            return;
        }
        
        container.innerHTML = ''; // clear "Loading..." before showing table
        // Create table
        const table = document.createElement('table');
        table.className = 'users-table';
        table.style.width = '100%';
        table.style.tableLayout = 'auto';
        table.innerHTML = `
            <thead>
                <tr>
                    <th style="width: 8%;">CODE</th>
                    <th style="width: 16%;">NAME</th>
                    <th style="width: 11%;">TIN</th>
                    <th style="width: 14%;">EMAIL</th>
                    <th style="width: 9%;">PHONE</th>
                    <th style="width: 16%;">ADDRESS</th>
                    <th style="width: 7%;">ZIP CODE</th>
                    <th style="width: 12%;">ACTIONS</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
        
        const tbody = table.querySelector('tbody');
        currentCustomers.forEach(customer => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><strong>${escapeHtml(customer.code || '-')}</strong></td>
                <td>${escapeHtml(customer.name)}</td>
                <td>${escapeHtml(customer.tin || '-')}</td>
                <td>${escapeHtml(customer.email || '-')}</td>
                <td>${escapeHtml(customer.phone || '-')}</td>
                <td>${escapeHtml(customer.address || '-')}</td>
                <td>${escapeHtml(customer.zip_code || '-')}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="editCustomer(${customer.id})">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteCustomer(${customer.id})">Delete</button>
                </td>
            `;
            tbody.appendChild(row);
        });
        
        container.appendChild(table);
    } catch (error) {
        console.error('Error loading payors/payees:', error);
        container.innerHTML = '<p style="text-align: center; color: var(--danger); padding: 40px;">Unable to load payors/payees. Check the console or try again.</p>';
        currentCustomers = [];
    }
}

function showCustomerModal(existingCustomer = null) {
    const isEditing = existingCustomer !== null;
    const modal = createModal(isEditing ? 'Edit Payor/PAYEE' : 'Add Payor/PAYEE', `
        <form id="form-customer">
            <div class="form-group">
                <label>Code:</label>
                <input type="text" id="customer-code" required placeholder="Enter code" value="${existingCustomer?.code || ''}" ${isEditing ? '' : ''}>
            </div>
            <div class="form-group">
                <label>Name:</label>
                <input type="text" id="customer-name" required value="${existingCustomer?.name || ''}">
            </div>
            <div class="form-group">
                <label>TIN (Tax Identification Number):</label>
                <input type="text" id="customer-tin" placeholder="Enter TIN" value="${existingCustomer?.tin || ''}">
            </div>
            <div class="form-group">
                <label>Email:</label>
                <input type="email" id="customer-email" value="${existingCustomer?.email || ''}">
            </div>
            <div class="form-group">
                <label>Phone:</label>
                <input type="text" id="customer-phone" value="${existingCustomer?.phone || ''}">
            </div>
            <div class="form-group">
                <label>Address:</label>
                <textarea id="customer-address">${existingCustomer?.address || ''}</textarea>
            </div>
            <div class="form-group">
                <label>ZIP Code:</label>
                <input type="text" id="customer-zip-code" placeholder="Enter ZIP code" value="${existingCustomer?.zip_code || ''}">
            </div>
            <div class="form-actions">
                <button type="submit" class="btn btn-primary">${isEditing ? 'Update' : 'Create'}</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
            </div>
        </form>
    `);
    
    document.getElementById('form-customer').addEventListener('submit', async (e) => {
        e.preventDefault();
        const code = document.getElementById('customer-code').value.trim();
        if (!code) {
            alert('Code is required');
            return;
        }
        
        const data = {
            code: code,
            name: document.getElementById('customer-name').value,
            tin: document.getElementById('customer-tin').value.trim() || null,
            email: document.getElementById('customer-email').value,
            phone: document.getElementById('customer-phone').value,
            address: document.getElementById('customer-address').value,
            zip_code: document.getElementById('customer-zip-code').value.trim() || null
        };
        
        try {
            const url = isEditing ? `/api/customers/${existingCustomer.id}` : '/api/customers';
            const method = isEditing ? 'PUT' : 'POST';
            
            const response = await fetch(url, {
                method: method,
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            });
            
            if (response.ok) {
                closeModal();
                loadCustomers();
                alert(isEditing ? 'Payor/PAYEE updated!' : 'Payor/PAYEE created!');
            } else {
                const error = await response.json();
                alert('Error: ' + error.error);
            }
        } catch (error) {
            alert(isEditing ? 'Error updating payor/payee' : 'Error creating payor/payee');
        }
    });
}

function editCustomer(customerId) {
    const customer = currentCustomers.find(c => c.id === customerId);
    if (customer) {
        showCustomerModal(customer);
    } else {
        alert('Customer not found');
    }
}

async function deleteCustomer(id) {
    if (!confirm('Delete this payor/payee?')) return;
    try {
        const response = await fetch(`/api/customers/${id}`, { method: 'DELETE' });
        const contentType = response.headers.get('content-type');
        
        if (contentType && contentType.includes('application/json')) {
            const data = await response.json();
            if (response.ok) {
                loadCustomers();
                alert('Payor/PAYEE deleted!');
            } else {
                alert('Error: ' + (data.error || 'Unknown error'));
            }
        } else {
            // Server returned HTML (likely an error page)
            const text = await response.text();
            alert('Server error: ' + response.status + ' ' + response.statusText + '. Please check the server logs.');
            console.error('Non-JSON response:', text.substring(0, 200));
        }
    } catch (error) {
        alert('Error deleting payor/payee: ' + error.message);
        console.error('Delete error:', error);
    }
}

// ==================== SUBSIDIARIES ====================

async function loadSubsidiaries() {
    try {
        const response = await fetch('/api/subsidiaries');
        const subsidiaries = await response.json();
        
        const container = document.getElementById('subsidiaries-list');
        container.innerHTML = '';
        
        if (subsidiaries.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No subsidiaries yet.</p>';
            return;
        }
        
        // Create table structure
        const table = document.createElement('table');
        table.className = 'subsidiaries-table';
        table.innerHTML = `
            <thead>
                <tr>
                    <th>SUB CODE</th>
                    <th>SUBSIDIARY</th>
                    <th>ACTIONS</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
        
        const tbody = table.querySelector('tbody');
        
        subsidiaries.forEach(subsidiary => {
            const row = document.createElement('tr');
            
            row.innerHTML = `
                <td>${subsidiary.subcode}</td>
                <td>${subsidiary.name}</td>
                <td>
                    <button class="btn btn-sm btn-primary" onclick="editSubsidiary(${subsidiary.id}, '${escapeHtml(subsidiary.subcode)}', '${escapeHtml(subsidiary.name)}')" title="Edit Subsidiary">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteSubsidiary(${subsidiary.id})">Delete</button>
                </td>
            `;
            tbody.appendChild(row);
        });
        
        container.appendChild(table);
    } catch (error) {
        console.error('Error loading subsidiaries:', error);
        document.getElementById('subsidiaries-list').innerHTML = '<p style="color: var(--danger);">Error loading subsidiaries</p>';
    }
}

function editSubsidiary(subsidiaryId, currentSubcode, currentName) {
    const newSubcode = prompt('Enter new Sub Code:', currentSubcode);
    if (newSubcode === null) return; // User cancelled
    
    const newName = prompt('Enter new Subsidiary Name:', currentName);
    if (newName === null) return; // User cancelled
    
    if (!newSubcode.trim() || !newName.trim()) {
        alert('Sub Code and Subsidiary Name are required');
        return;
    }
    
    fetch(`/api/subsidiaries/${subsidiaryId}`, {
        method: 'PUT',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            subcode: newSubcode.trim(),
            name: newName.trim()
        })
    })
    .then(response => {
        if (response.ok) {
            loadSubsidiaries();
            alert('Subsidiary updated successfully');
        } else {
            return response.json().then(error => {
                alert('Error: ' + (error.error || 'Failed to update subsidiary'));
            });
        }
    })
    .catch(error => {
        console.error('Error updating subsidiary:', error);
        alert('Error updating subsidiary');
    });
}

async function deleteSubsidiary(subsidiaryId) {
    if (!confirm('Are you sure you want to delete this subsidiary? This will remove all links to accounts and customers.')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/subsidiaries/${subsidiaryId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadSubsidiaries(); // Reload the list
            alert('Subsidiary deleted successfully');
        } else {
            const error = await response.json();
            alert('Error: ' + (error.error || 'Failed to delete subsidiary'));
        }
    } catch (error) {
        console.error('Error deleting subsidiary:', error);
        alert('Error deleting subsidiary: ' + error.message);
    }
}

// Show linked accounts for a subsidiary
function showAddSubsidiaryModal() {
    const modalContent = `
        <form id="form-add-subsidiary">
            <div class="form-group">
                <label for="subsidiary-subcode">Sub Code:</label>
                <input type="text" id="subsidiary-subcode" required placeholder="Enter sub code">
            </div>
            <div class="form-group">
                <label for="subsidiary-name">Subsidiary Name:</label>
                <input type="text" id="subsidiary-name" required placeholder="Enter subsidiary name">
            </div>
            <div class="form-actions" style="margin-top: 20px; display: flex; gap: 10px; justify-content: flex-end;">
                <button type="button" class="btn btn-primary" onclick="saveNewSubsidiary()">Save</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
            </div>
        </form>
    `;
    
    createModal('Add Subsidiary', modalContent);
}

// Generate random 4-digit code
function generateRandomSubcode() {
    return String(Math.floor(1000 + Math.random() * 9000));
}

// Auto-create new subsidiary from journal entry
async function createNewSubsidiary(input, accountId, name, accountCode, row) {
    const subcode = generateRandomSubcode();
    const suggestionsDiv = input.nextElementSibling;
    
    // Show loading state
    const originalValue = input.value;
    input.disabled = true;
    input.style.opacity = '0.6';
    
    try {
        const response = await fetch('/api/subsidiaries', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                account_id: parseInt(accountId),
                subcode: subcode,
                name: name
            })
        });
        
        if (response.ok) {
            const newSubsidiary = await response.json();
            
            // Clear the cache for this account to reload
            if (subsidiariesCache[accountCode]) {
                delete subsidiariesCache[accountCode];
            }
            
            // Reload subsidiaries for this account
            await loadSubsidiariesForAccount(row, accountCode);
            
            // Set the input value to the created subsidiary
            input.value = name;
            suggestionsDiv.style.display = 'none';
            
            console.log(`Created new subsidiary "${name}" with subcode ${subcode}`);
        } else {
            const error = await response.json();
            alert('Error creating subsidiary: ' + (error.error || 'Unknown error'));
            input.value = originalValue;
        }
    } catch (error) {
        console.error('Error creating subsidiary:', error);
        alert('Error creating subsidiary. Please try again.');
        input.value = originalValue;
    } finally {
        input.disabled = false;
        input.style.opacity = '1';
    }
}

// Generate random 4-digit code
function generateRandomSubcode() {
    return String(Math.floor(1000 + Math.random() * 9000));
}

// Auto-create new subsidiary from journal entry
async function createNewSubsidiary(input, accountId, name, accountCode, row) {
    const subcode = generateRandomSubcode();
    const suggestionsDiv = input.nextElementSibling;
    
    // Show loading state
    const originalValue = input.value;
    input.disabled = true;
    input.style.opacity = '0.6';
    
    try {
        const response = await fetch('/api/subsidiaries', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                account_id: parseInt(accountId),
                subcode: subcode,
                name: name
            })
        });
        
        if (response.ok) {
            const newSubsidiary = await response.json();
            
            // Clear the cache for this account to reload
            if (subsidiariesCache[accountCode]) {
                delete subsidiariesCache[accountCode];
            }
            
            // Reload subsidiaries for this account
            await loadSubsidiariesForAccount(row, accountCode);
            
            // Set the input value to the created subsidiary
            input.value = name;
            suggestionsDiv.style.display = 'none';
            
            console.log(`Created new subsidiary "${name}" with subcode ${subcode}`);
        } else {
            const error = await response.json();
            alert('Error creating subsidiary: ' + (error.error || 'Unknown error'));
            input.value = originalValue;
        }
    } catch (error) {
        console.error('Error creating subsidiary:', error);
        alert('Error creating subsidiary. Please try again.');
        input.value = originalValue;
    } finally {
        input.disabled = false;
        input.style.opacity = '1';
    }
}

async function saveNewSubsidiary() {
    const subcode = document.getElementById('subsidiary-subcode').value.trim();
    const name = document.getElementById('subsidiary-name').value.trim();
    
    if (!subcode || !name) {
        alert('Please fill in all fields');
        return;
    }
    
    try {
        const response = await fetch('/api/subsidiaries', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                account_id: null, // No account required
                subcode: subcode,
                name: name
            })
        });
        
        if (response.ok) {
            closeModal();
            loadSubsidiaries(); // Reload the list
            alert('Subsidiary added successfully');
        } else {
            const error = await response.json();
            alert('Error: ' + error.error);
        }
    } catch (error) {
        console.error('Error adding subsidiary:', error);
        alert('Error adding subsidiary');
    }
}

function deleteSubsidiaryFromList(accountCode, subsidiaryName) {
    if (!confirm(`Delete subsidiary "${subsidiaryName}" from account ${accountCode}?`)) return;
    
    const subsidiaries = getAccountSubsidiaries(accountCode);
    const index = subsidiaries.indexOf(subsidiaryName);
    if (index > -1) {
        subsidiaries.splice(index, 1);
        saveAccountSubsidiaries(accountCode, subsidiaries);
        loadSubsidiaries();
        alert('Subsidiary deleted successfully!');
    }
}

// ==================== BOOKS OF ACCOUNTS ====================

/** Open the correct book tab and highlight unbalanced voucher(s) with heartbeat. */
function goToUnbalancedVoucher(documentType, entryId) {
    try {
        sessionStorage.setItem('highlightUnbalancedIds', JSON.stringify([entryId]));
    } catch (e) {}
    const tabByDoc = { 'CV': 'disbursement', 'OR': 'receipts', 'PO': 'purchases', 'JV': 'journal-book', 'SI': 'sales-book' };
    const tab = tabByDoc[documentType] || 'journal-book';
    switchToTab(tab);
    history.pushState({ tab }, '', tab === 'dashboard' ? '/dashboard' : '/' + tab);
    loadBookEntries(documentType);
}

// Cache for book entries so search can filter without re-fetching
let allBookEntriesCache = {};

function filterBookEntries(documentType) {
    renderBookEntries(documentType);
}

// Generic function to load entries for any book type
async function loadBookEntries(documentType) {
    let highlightIds = [];
    try {
        highlightIds = JSON.parse(sessionStorage.getItem('highlightUnbalancedIds') || '[]');
    } catch (e) {}
    try {
        const response = await fetch(`/api/journal?document_type=${documentType}`);
        const entries = await response.json();
        allBookEntriesCache[documentType] = entries;
        renderBookEntries(documentType, highlightIds);
    } catch (error) {
        console.error('Error loading journal entries:', error);
    }
}

function renderBookEntries(documentType, highlightIdsFromStorage) {
    let highlightIds = highlightIdsFromStorage;
    if (highlightIds === undefined) {
        try {
            highlightIds = JSON.parse(sessionStorage.getItem('highlightUnbalancedIds') || '[]');
        } catch (e) { highlightIds = []; }
    }
    const entries = allBookEntriesCache[documentType] || [];
    const searchEl = document.getElementById('book-search-' + documentType);
    const searchVal = (searchEl && searchEl.value) ? searchEl.value.trim().toLowerCase() : '';
    const docTypeMap = {
        'CV': { prefix: 'CV-', title: 'DISBURSEMENT VOUCHER' },
        'OR': { prefix: 'OR-', title: 'OFFICIAL RECEIPT' },
        'PO': { prefix: 'PO-', title: 'PURCHASE ORDER' },
        'JV': { prefix: 'JV-', title: 'JOURNAL VOUCHER' },
        'SI': { prefix: 'SI-', title: 'SALES INVOICE' }
    };
    const docInfo = docTypeMap[documentType] || docTypeMap['CV'];
    const prefix = docInfo.prefix;
    const filteredEntries = searchVal === ''
        ? entries
        : entries.filter(entry => {
            const savedRef = (entry.reference && String(entry.reference).trim()) || '';
            const docNumber = savedRef !== '' ? savedRef : `${prefix}${String(entry.id).padStart(3, '0')}`;
            return docNumber.toLowerCase().indexOf(searchVal) !== -1;
        });

    const containerMap = {
        'CV': 'disbursement-list',
        'OR': 'receipts-list',
        'PO': 'purchases-list',
        'JV': 'journal-book-list',
        'SI': 'sales-book-list'
    };
    const containerId = containerMap[documentType];
    if (!containerId) return;
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = '';

    const bookNames = {
        'CV': 'disbursement vouchers',
        'OR': 'receipts',
        'PO': 'purchase orders',
        'JV': 'journal vouchers',
        'SI': 'sales entries'
    };

    if (filteredEntries.length === 0) {
        container.innerHTML = searchVal
            ? `<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No ${bookNames[documentType]} match "${escapeHtml(searchVal)}".</p>`
            : `<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No ${bookNames[documentType]} yet.</p>`;
        return;
    }

    const withholdingAccountCodes = ['20204', '20205', '20206', '20207', '20208', '20209', '20210'];
    function entryHasWithholding(entry) {
        return (entry.postings || []).some(p => {
            const code = String(p.account_code || '').trim();
            return withholdingAccountCodes.includes(code);
        });
    }

    filteredEntries.forEach(entry => {
        const debits = entry.postings.filter(p => p.type === 'debit');
        const credits = entry.postings.filter(p => p.type === 'credit');
        const hasWithholding = entryHasWithholding(entry);
        const totalDebits = debits.reduce((sum, p) => sum + parseFloat(p.amount || 0), 0);
        const totalCredits = credits.reduce((sum, p) => sum + parseFloat(p.amount || 0), 0);
        
        const item = document.createElement('div');
        item.className = 'journal-entry-card' + (highlightIds.includes(entry.id) ? ' entry-unbalanced' : '');
        item.style.cssText = 'background: var(--bg-card); border: 1px solid var(--border-color); border-radius: 4px; margin-bottom: 24px; overflow: hidden; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15), 0 2px 4px rgba(0, 0, 0, 0.1);';
        if (highlightIds.includes(entry.id)) item.setAttribute('data-unbalanced', '1');
        
        const voucherTitle = docInfo.title;
        
            // Always use the saved reference when the user typed a custom number; otherwise fall back to prefix+id
            const savedRef = (entry.reference && String(entry.reference).trim()) || '';
            const docNumber = savedRef !== ''
                ? savedRef
                : `${prefix}${String(entry.id).padStart(3, '0')}`;
            const payeeName = entry.payable_name || '';
            
            // Build table rows
            let entriesHtml = '';
            
            // Sort: debits first, then credits
            const allPostings = [...entry.postings].sort((a, b) => {
                if (a.type === 'debit' && b.type === 'credit') return -1;
                if (a.type === 'credit' && b.type === 'debit') return 1;
                return 0;
            });
            
            // Only show subsidiary when it has a real value (not empty, not "N/A"); hide column when none have subsidiary
            const hasSubsidiary = (p) => {
                const s = (p.subsidiary && String(p.subsidiary).trim()) || '';
                return s !== '' && s.toUpperCase() !== 'N/A';
            };
            const hasAnySubsidiary = allPostings.some(hasSubsidiary);
            const subsidiaryDisplay = (p) => hasSubsidiary(p) ? String(p.subsidiary).trim() : '';

            allPostings.forEach((posting, index) => {
                const amount = parseFloat(posting.amount || 0);
                const subText = subsidiaryDisplay(posting);
                const subCell = hasAnySubsidiary
                    ? `<td style="padding: 16px 20px; color: var(--text-secondary); font-size: 14px; border-right: 1px solid var(--border-color); white-space: nowrap;">${escapeHtml(subText)}</td>`
                    : '';
                entriesHtml += `
                    <tr style="border-bottom: 1px solid var(--border-color);">
                        ${subCell}
                        <td style="padding: 16px 20px; color: var(--text-primary); font-size: 16px; border-right: 1px solid var(--border-color);">${escapeHtml(posting.account_name)}</td>
                        <td style="padding: 16px 20px; text-align: right; color: ${posting.type === 'debit' ? 'var(--text-primary)' : 'var(--text-muted)'}; font-size: 16px; font-family: monospace; border-right: 1px solid var(--border-color);">
                            ${posting.type === 'debit' ? formatCurrency(amount) : ''}
                        </td>
                        <td style="padding: 16px 20px; text-align: right; color: ${posting.type === 'credit' ? 'var(--text-primary)' : 'var(--text-muted)'}; font-size: 16px; font-family: monospace;">
                            ${posting.type === 'credit' ? formatCurrency(amount) : ''}
                        </td>
                    </tr>
                `;
            });

            const subsidiaryHeader = hasAnySubsidiary
                ? '<th style="padding: 16px 20px; text-align: left; font-weight: 600; font-size: 13px; color: var(--text-primary); text-transform: uppercase; letter-spacing: 0.5px; border-right: 1px solid var(--border-color); width: 18%;">Subsidiary</th>'
                : '';
            const accountTitleWidth = hasAnySubsidiary ? '37%' : '55%';
            const totalRowSubCell = hasAnySubsidiary ? '<td style="padding: 18px 20px; border-right: 1px solid var(--border-color);"></td>' : '';
            
            item.innerHTML = `
                <div style="background: var(--bg-elevated); border-bottom: 2px solid var(--border-color); padding: 24px 28px;">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                        <div style="flex: 1;">
                            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; position: relative;">
                                <div style="display: flex; align-items: center; gap: 20px;">
                                    <div style="font-size: 26px; font-weight: 700; color: var(--text-primary); letter-spacing: 0.5px;">${escapeHtml(docNumber)}</div>
                                </div>
                                <div style="position: absolute; left: 50%; transform: translateX(-50%); font-size: 22px; color: var(--text-primary); font-weight: 700; text-transform: uppercase; letter-spacing: 1px;">${voucherTitle}</div>
                                <div style="display: flex; gap: 10px;">
                                    <button class="btn btn-sm btn-secondary" onclick="viewJournalEntry(${entry.id}, '${documentType}')" style="padding: 10px 20px; font-size: 14px; border-radius: 4px;">View</button>
                                    <button class="btn btn-sm btn-primary" onclick="printJournalEntry(${entry.id}, '${documentType}')" style="padding: 10px 20px; font-size: 14px; border-radius: 4px;">Print</button>
                                    ${hasWithholding ? `<button class="btn btn-sm btn-primary" onclick="print2307Form(${entry.id}, '${documentType}')" style="padding: 10px 20px; font-size: 14px; border-radius: 4px; background: #0d9488;">Print 2307</button>` : ''}
                                    <button class="btn btn-sm btn-danger" onclick="deleteJournalEntry(${entry.id}, '${documentType}')" style="padding: 10px 20px; font-size: 14px; border-radius: 4px;">Delete</button>
                                </div>
                            </div>
                            <div style="display: flex; align-items: flex-start; gap: 24px; flex-wrap: wrap;">
                                <div style="display: flex; flex-direction: column; gap: 8px; min-width: 200px;">
                                    ${payeeName ? `<div style="font-weight: 600; color: var(--text-primary); font-size: 18px;">${escapeHtml(payeeName)}</div>` : ''}
                                    <div style="font-size: 15px; color: var(--text-secondary);">${formatDate(entry.date)}</div>
                                </div>
                                ${entry.description ? `
                                    <div style="background: var(--bg-primary); border: 2px solid var(--border-color); border-radius: 6px; padding: 14px 18px; flex: 1; min-width: 300px;">
                                        <div style="font-size: 12px; font-weight: 600; color: var(--text-secondary); text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 6px;">PARTICULARS:</div>
                                        <div style="font-size: 15px; color: var(--text-primary); font-weight: 500; line-height: 1.5;">
                                            ${escapeHtml(entry.description)}
                                        </div>
                                    </div>
                                ` : ''}
                            </div>
                        </div>
                    </div>
                </div>
                <div style="padding: 0;">
                    <table style="width: 100%; border-collapse: collapse; font-size: 16px; border: 1px solid var(--border-color);">
                        <thead>
                            <tr style="background: var(--table-header-bg); border-bottom: 2px solid var(--border-color);">
                                ${subsidiaryHeader}
                                <th style="padding: 16px 20px; text-align: left; font-weight: 600; font-size: 13px; color: var(--text-primary); text-transform: uppercase; letter-spacing: 0.5px; border-right: 1px solid var(--border-color); width: ${accountTitleWidth};">Account Title</th>
                                <th style="padding: 16px 20px; text-align: right; font-weight: 600; font-size: 13px; color: var(--text-primary); text-transform: uppercase; letter-spacing: 0.5px; border-right: 1px solid var(--border-color); width: 22.5%;">Debit</th>
                                <th style="padding: 16px 20px; text-align: right; font-weight: 600; font-size: 13px; color: var(--text-primary); text-transform: uppercase; letter-spacing: 0.5px; width: 22.5%;">Credit</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${entriesHtml}
                        </tbody>
                        <tfoot>
                            <tr style="background: var(--bg-elevated); border-top: 2px solid var(--border-color);">
                                ${totalRowSubCell}
                                <td style="padding: 18px 20px; text-align: left; color: var(--text-primary); font-weight: 700; font-size: 16px; border-right: 1px solid var(--border-color);">BALANCES:</td>
                                <td style="padding: 18px 20px; text-align: right; color: var(--text-primary); font-weight: 700; font-size: 16px; font-family: monospace; border-right: 1px solid var(--border-color);">${formatCurrency(totalDebits)}</td>
                                <td style="padding: 18px 20px; text-align: right; color: var(--text-primary); font-weight: 700; font-size: 16px; font-family: monospace;">${formatCurrency(totalCredits)}</td>
                            </tr>
                        </tfoot>
                    </table>
                </div>
            `;
            container.appendChild(item);
    });
    if (highlightIds.length > 0) {
        const first = container.querySelector('.entry-unbalanced');
        if (first) setTimeout(() => first.scrollIntoView({ behavior: 'smooth', block: 'center' }), 300);
        try { sessionStorage.removeItem('highlightUnbalancedIds'); } catch (e) {}
    }
}

async function deleteJournalEntry(entryId, documentType = 'CV') {
    if (!confirm('Are you sure you want to delete this entry? This action cannot be undone.')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/journal/${entryId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadBookEntries(documentType); // Reload the correct book list
            alert('Entry deleted successfully');
        } else {
            // Try to get error message from response
            let errorMessage = 'Failed to delete entry';
            try {
                const errorData = await response.json();
                errorMessage = errorData.error || errorMessage;
            } catch (e) {
                errorMessage = `Server error: ${response.status} ${response.statusText}`;
            }
            console.error('Delete error:', errorMessage);
            alert('Error: ' + errorMessage);
        }
    } catch (error) {
        console.error('Error deleting entry:', error);
        alert('Error deleting entry: ' + (error.message || 'Network error'));
    }
}

async function showJournalModal(existingEntry = null, documentType = 'CV') {
    await loadAccounts();
    
    const today = new Date().toISOString().split('T')[0];
    const isEditing = existingEntry !== null;
    
    // Map document types to titles and prefixes
    const docTypeMap = {
        'CV': { title: 'Disbursement Voucher', prefix: 'CV-' },
        'OR': { title: 'Official Receipt', prefix: 'OR-' },
        'PO': { title: 'Purchase Order', prefix: 'PO-' },
        'JV': { title: 'Journal Voucher', prefix: 'JV-' },
        'SI': { title: 'Sales Invoice', prefix: 'SI-' }
    };
    
    // If editing, get document type from entry, otherwise use provided type
    if (isEditing && existingEntry.document_type) {
        documentType = existingEntry.document_type;
    }
    
    const docInfo = docTypeMap[documentType] || docTypeMap['CV'];
    const modalTitle = isEditing ? `Edit ${docInfo.title}` : docInfo.title;
    const prefix = docInfo.prefix;
    
    // Get next document number - MUST await before creating modal
    let docNumber = `${prefix}001`;
    if (!isEditing) {
        try {
            console.log(`=== Fetching next ${documentType} number ===`);
            // Add cache-busting parameter to ensure fresh data
            const apiUrl = `/api/journal/next-doc-number?document_type=${documentType}&t=${Date.now()}`;
            console.log('API URL:', apiUrl);
            
            const response = await fetch(apiUrl);
            console.log(`${documentType} number API response status:`, response.status, response.statusText);
            
            if (response.ok) {
                const data = await response.json();
                console.log(`${documentType} number API full response:`, JSON.stringify(data, null, 2));
                
                if (data.next_number) {
                    docNumber = data.next_number;
                    console.log(`[OK] Next ${documentType} number set to:`, docNumber);
                } else {
                    console.warn(`[WARN] No next_number in response, using default ${prefix}001`);
                }
                
                // Log debug info if available
                if (data.debug) {
                    console.log('Debug info:', data.debug);
                }
            } else {
                console.error(`[ERR] Failed to get ${documentType} number, status:`, response.status);
                const errorText = await response.text();
                console.error('Error response:', errorText);
                try {
                    const errorData = JSON.parse(errorText);
                    console.error('Error details:', errorData);
                } catch (e) {
                    console.error('Could not parse error as JSON');
                }
            }
        } catch (error) {
            console.error(`Exception getting ${documentType} number:`, error);
            console.error('Error name:', error.name);
            console.error('Error message:', error.message);
            console.error('Error stack:', error.stack);
        }
    } else {
        // For editing, use the existing reference or generate from ID
        docNumber = existingEntry.reference || `${prefix}${String(existingEntry.id).padStart(3, '0')}`;
        console.log(`Editing mode - ${documentType} number:`, docNumber);
    }
    
    console.log(`=== Final ${documentType} number before creating modal:`, docNumber, '===');
    
    const currentCompanyName = document.querySelector('.company-name')?.textContent?.trim() || 'DELODUR CORPORATION';
    const modal = createModal(modalTitle, `
            <div class="check-voucher">
                <form id="form-journal" autocomplete="off">
                    <!-- Header Section -->
                    <div class="cv-header">
                        <div class="cv-company">
                            <h2>${currentCompanyName}</h2>
                        </div>
                        <div class="cv-number">
                            <label>${documentType} NUMBER:</label>
                            <input type="text" id="voucher-number" value="${docNumber}" placeholder="e.g. ${prefix}001" title="Editable; this reference will be saved." autocomplete="off">
                        </div>
                    </div>
                    
                    <div class="cv-title">
                        <h3>${docInfo.title.toUpperCase()}</h3>
                    </div>
                    
                    <!-- Main Info Section -->
                    <div class="cv-main-info">
                        <div class="cv-payable" style="position: relative;">
                            <label>PAYABLE NAME:</label>
                            <input type="text" id="payable-name" placeholder="Enter payable name" autocomplete="off" oninput="handlePayableNameInput(this)" onkeydown="handlePayableNameKeydown(event, this)" onfocus="handleInputFocus(this)">
                            <div class="autocomplete-suggestions" style="display: none; position: absolute; top: 100%; left: 0; right: 0; z-index: 1000;"></div>
                        </div>
                        <div class="cv-figures">
                            <label>FIGURES:</label>
                            <input type="number" id="total-amount" step="0.01" min="0" placeholder="0.00" oninput="updateAmountWordsFromFigures(this)">
                        </div>
                    </div>
                    
                    <div class="cv-secondary-info">
                        <div class="cv-amount-words">
                            <label>AMOUNT IN WORDS:</label>
                            <input type="text" id="amount-words" placeholder="Amount in words (auto-calculated)" readonly autocomplete="off" tabindex="-1">
                        </div>
                        <div class="cv-check-number">
                            <label>CHECK NUMBER:</label>
                            <input type="text" id="check-number" placeholder="Check number" autocomplete="off">
                        </div>
                    </div>
                    
                    <div class="cv-particulars">
                        <div class="cv-particulars-left">
                            <label>PARTICULARS:</label>
                            <textarea id="journal-description" required placeholder="Enter transaction description" autocomplete="off"></textarea>
                        </div>
                        <div class="cv-particulars-right">
                            <label>DATE:</label>
                            <input type="date" id="journal-date" required value="${today}">
                            <div style="margin-top: 12px; display: flex; align-items: center; gap: 8px;">
                                <label style="display: flex; align-items: center; gap: 6px; cursor: pointer; font-weight: 500; user-select: none;">
                                    <input type="checkbox" id="input-tax-auto-compute" onchange="runTaxAutoComputeWhenCheckboxToggled(this)" title="When ON, 12% Input Tax (10304) debit is auto-calculated from other debits">
                                    <span>Auto compute Input Tax (12%)</span>
                                </label>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Accounting Entry Table -->
                    <div class="cv-accounting">
                        <table class="cv-table">
                            <thead>
                                <tr>
                                    <th>CODE</th>
                                    <th class="subsidiary-header" style="display: none;">SUBSIDIARY</th>
                                    <th>ACCOUNT TITLE</th>
                                    <th>DEBIT</th>
                                    <th>CREDIT</th>
                                    <th></th>
                                </tr>
                            </thead>
                            <tbody id="journal-postings">
                                <tr class="posting-row">
                                    <td style="position: relative;">
                                        <input type="text" class="journal-account-code" placeholder="Code" oninput="handleAccountCodeInput(this)" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" onkeydown="handleAccountCodeKeydown(event, this)" onfocus="handleInputFocus(this); recordTaxFieldFocus(this)" data-account-id="" autocomplete="off">
                                        <div class="autocomplete-suggestions" style="display: none;"></div>
                                    </td>
                                    <td class="subsidiary-cell" style="position: relative; display: none;">
                                        <input type="text" class="journal-subsidiary" placeholder="" oninput="handleSubsidiaryInput(this)" onkeydown="handleSubsidiaryKeydown(event, this)" onfocus="handleInputFocus(this)" autocomplete="off" value="N/A" disabled style="color: var(--text-muted); background-color: var(--bg-elevated); font-style: italic;">
                                        <div class="autocomplete-suggestions" style="display: none;"></div>
                                    </td>
                                    <td style="position: relative;">
                                        <input type="text" class="journal-account-name" placeholder="Account Title" oninput="handleAccountNameInput(this)" onkeydown="handleAccountNameKeydown(event, this)" onfocus="handleInputFocus(this)" autocomplete="off">
                                        <div class="autocomplete-suggestions" style="display: none;"></div>
                                    </td>
                                    <td>
                                        <input type="number" class="journal-debit" step="0.01" min="0" onfocus="recordTaxFieldFocus(this)" oninput="updateJournalBalances()" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" placeholder="">
                                    </td>
                                    <td>
                                        <input type="number" class="journal-credit" step="0.01" min="0" onfocus="recordTaxFieldFocus(this)" oninput="updateJournalBalances()" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" placeholder="">
                                    </td>
                                    <td>
                                        <button type="button" class="remove-btn" onclick="removePostingRow(this)">×</button>
                                    </td>
                                </tr>
                                <tr class="posting-row">
                                    <td style="position: relative;">
                                        <input type="text" class="journal-account-code" placeholder="Code" oninput="handleAccountCodeInput(this)" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" onkeydown="handleAccountCodeKeydown(event, this)" onfocus="handleInputFocus(this); recordTaxFieldFocus(this)" data-account-id="" autocomplete="off">
                                        <div class="autocomplete-suggestions" style="display: none;"></div>
                                    </td>
                                    <td class="subsidiary-cell" style="position: relative; display: none;">
                                        <input type="text" class="journal-subsidiary" placeholder="" oninput="handleSubsidiaryInput(this)" onkeydown="handleSubsidiaryKeydown(event, this)" onfocus="handleInputFocus(this)" autocomplete="off" value="N/A" disabled style="color: var(--text-muted); background-color: var(--bg-elevated); font-style: italic;">
                                        <div class="autocomplete-suggestions" style="display: none;"></div>
                                    </td>
                                    <td style="position: relative;">
                                        <input type="text" class="journal-account-name" placeholder="Account Title" oninput="handleAccountNameInput(this)" onkeydown="handleAccountNameKeydown(event, this)" onfocus="handleInputFocus(this)" autocomplete="off">
                                        <div class="autocomplete-suggestions" style="display: none;"></div>
                                    </td>
                                    <td>
                                        <input type="number" class="journal-debit" step="0.01" min="0" onfocus="recordTaxFieldFocus(this)" oninput="updateJournalBalances()" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" placeholder="">
                                    </td>
                                    <td>
                                        <input type="number" class="journal-credit" step="0.01" min="0" onfocus="recordTaxFieldFocus(this)" oninput="updateJournalBalances()" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" placeholder="">
                                    </td>
                                    <td>
                                        <button type="button" class="remove-btn" onclick="removePostingRow(this)">×</button>
                                    </td>
                                </tr>
                            </tbody>
                             <tfoot>
                                <tr class="cv-totals">
                                    <td class="balances-cell" colspan="3">BALANCES:</td>
                                    <td><span id="total-debit">₱0.00</span></td>
                                    <td><span id="total-credit">₱0.00</span></td>
                                    <td></td>
                                </tr>
                            </tfoot>
                        </table>
                        <button type="button" class="btn btn-secondary" onclick="addVoucherPostingRow()">+ Add Row</button>
                    </div>
                    
                    <div class="cv-actions">
                        <button type="submit" class="btn btn-primary">Create Entry</button>
                        <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                    </div>
                </form>
            </div>
        `);
        
        // Make the Disbursement Voucher modal larger than other modals
        try {
            const modalContent = modal.querySelector('.modal-content');
            if (modalContent) {
                modalContent.style.maxWidth = '1200px';
                modalContent.style.width = '95%';
            }
        } catch (e) {
            console.warn('Could not resize journal modal:', e);
        }
        
        // Setup account name auto-fill
        document.querySelectorAll('#journal-postings .journal-account').forEach(select => {
            select.addEventListener('change', function() {
                updateAccountCode(this);
            });
        });
        
        // Add event listener for form submission - with safety check
        const formJournal = document.getElementById('form-journal');
        if (!formJournal) {
            console.error('[ERR] form-journal element not found! Cannot set up form submission handler.');
            return;
        }
        
        formJournal.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const dateVal = document.getElementById('journal-date')?.value?.trim();
            const descVal = document.getElementById('journal-description')?.value?.trim();
            const voucherNumberField = document.getElementById('voucher-number');
            const capturedDocNumber = voucherNumberField ? (voucherNumberField.value || voucherNumberField.getAttribute('value') || '').trim() : '';
            
            if (!dateVal) {
                alert('Please enter the date.');
                return;
            }
            if (!descVal) {
                alert('Please enter the description (particulars).');
                return;
            }
            if (!capturedDocNumber) {
                alert(`${documentType} number is required.`);
                return;
            }
            
            const postings = [];
            let totalDebit = 0;
            let totalCredit = 0;
            let invalidRow = null;
            document.querySelectorAll('#journal-postings .posting-row').forEach(row => {
                const accountCodeInput = row.querySelector('.journal-account-code');
                const accountId = accountCodeInput ? accountCodeInput.getAttribute('data-account-id') : '';
                const debit = parseFloat(row.querySelector('.journal-debit').value) || 0;
                const credit = parseFloat(row.querySelector('.journal-credit').value) || 0;
                const subsidiaryElement = row.querySelector('.journal-subsidiary');
                const subsidiary = subsidiaryElement ? (subsidiaryElement.value || '').trim() : '';
                
                if (debit > 0 || credit > 0) {
                    if (!accountId) {
                        invalidRow = row;
                    } else {
                        totalDebit += debit;
                        totalCredit += credit;
                        if (debit > 0) {
                            postings.push({
                                account_id: parseInt(accountId),
                                type: 'debit',
                                amount: debit,
                                subsidiary: subsidiary
                            });
                        }
                        if (credit > 0) {
                            postings.push({
                                account_id: parseInt(accountId),
                                type: 'credit',
                                amount: credit,
                                subsidiary: subsidiary
                            });
                        }
                    }
                }
            });
            if (invalidRow) {
                alert('Every line with an amount must have a valid account. Please select an account from the list for the row with amount.');
                invalidRow.querySelector('.journal-account-code')?.focus();
                return;
            }
            
            if (postings.length < 2) {
                alert('Please enter at least 2 postings (one debit and one credit) with valid account codes.');
                return;
            }
            const diff = Math.abs(totalDebit - totalCredit);
            if (diff > 0.01) {
                alert('Debits and credits must be equal. Total Debit: ' + totalDebit.toFixed(2) + ', Total Credit: ' + totalCredit.toFixed(2));
                return;
            }
            
            // Use the document number captured at form submission start
            const docNumber = capturedDocNumber;
            
            console.log('=== FORM SUBMISSION STARTED ===');
            console.log(`Captured ${documentType} number at submission time:`, capturedDocNumber);
            
            console.log('=== Creating Journal Entry ===');
            console.log(`Using ${documentType} number captured at submission:`, docNumber);
            
            // Final verification - check field one more time
            const finalCheck = document.getElementById('voucher-number');
            if (finalCheck && finalCheck.value !== docNumber) {
                console.warn(`[WARN] ${documentType} number mismatch! Field now shows:`, finalCheck.value, 'but using captured:', docNumber);
            }
            
            const totalAmountEl = document.getElementById('total-amount');
            const amountWordsEl = document.getElementById('amount-words');
            const figuresValue = totalAmountEl && totalAmountEl.value !== '' ? parseFloat(totalAmountEl.value) : null;
            const data = {
                date: document.getElementById('journal-date').value,
                description: document.getElementById('journal-description').value,
                reference: docNumber,
                document_type: documentType,
                payable_name: document.getElementById('payable-name') ? document.getElementById('payable-name').value : '',
                check_number: document.getElementById('check-number') ? document.getElementById('check-number').value : '',
                figures: figuresValue,
                amount_in_words: amountWordsEl ? amountWordsEl.value.trim() : '',
                postings: postings
            };
            
            console.log('Data being sent to API:', JSON.stringify(data, null, 2));
            console.log('Reference field value:', data.reference);
            
            try {
                const url = isEditing ? `/api/journal/${existingEntry.id}` : '/api/journal';
                const method = isEditing ? 'PUT' : 'POST';
                
                console.log(`Sending ${method} request to: ${url}`);
                
                const response = await fetch(url, {
                    method: method,
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                if (response.ok) {
                    const result = await response.json();
                    console.log('[OK] Journal entry created successfully:', result);
                    console.log('Saved reference field:', result.reference);
                    closeModal();
                    loadBookEntries(documentType);
                    loadDashboard();
                    loadTransactions();
                } else {
                    const error = await response.json();
                    console.error('Error creating journal entry:', error);
                    alert('Error creating journal entry: ' + (error.error || 'Unknown error'));
                }
            } catch (error) {
                console.error('Exception creating journal entry:', error);
                alert('Error creating journal entry: ' + error.message);
            }
        });
        
        // Initialize balances and table structure
        updateJournalBalances();
        updateBalancesRowColspan(); // Use dynamic colspan
        
        // Initialize all subsidiary fields to N/A
        document.querySelectorAll('.journal-subsidiary').forEach(input => {
            if (!input.value || input.value.trim() === '') {
                input.value = 'N/A';
                input.disabled = true;
                input.style.color = '#999';
                input.style.backgroundColor = '#f5f5f5';
                input.style.fontStyle = 'italic';
            }
        });
        
        // Ensure all subsidiary cells are initially hidden
        document.querySelectorAll('.subsidiary-cell').forEach(cell => {
            cell.style.display = 'none';
        });
        const subsidiaryHeader = document.querySelector('.subsidiary-header');
        if (subsidiaryHeader) {
            subsidiaryHeader.style.display = 'none';
        }
        
        // If editing, populate the form with existing data
        if (isEditing && existingEntry) {
            console.log('Populating form with existing entry:', existingEntry);
            
            // Use setTimeout to ensure DOM is fully rendered
            setTimeout(() => {
                // Populate basic fields
                const dateField = document.getElementById('journal-date');
                const descField = document.getElementById('journal-description');
                const voucherField = document.getElementById('voucher-number');
                const payableField = document.getElementById('payable-name');
                const checkField = document.getElementById('check-number');
                
                if (dateField) dateField.value = existingEntry.date.split('T')[0];
                if (descField) descField.value = existingEntry.description || '';
                if (voucherField) voucherField.value = existingEntry.reference || `${documentType}-${String(existingEntry.id).padStart(3, '0')}`;
                if (payableField) payableField.value = existingEntry.payable_name || '';
                if (checkField) checkField.value = existingEntry.check_number || '';
                const totalAmountField = document.getElementById('total-amount');
                const amountWordsField = document.getElementById('amount-words');
                if (totalAmountField && existingEntry.figures != null && existingEntry.figures !== '') {
                    totalAmountField.value = parseFloat(existingEntry.figures).toFixed(2);
                }
                if (amountWordsField && existingEntry.amount_in_words) {
                    amountWordsField.value = existingEntry.amount_in_words;
                }
                
                console.log('Basic fields populated');
                
                // Populate postings
                const tbody = document.getElementById('journal-postings');
                if (tbody && existingEntry.postings) {
                    console.log('Populating postings:', existingEntry.postings);
                    
                    // Clear existing rows except the first two
                    const rows = tbody.querySelectorAll('.posting-row');
                    for (let i = rows.length - 1; i >= 2; i--) {
                        rows[i].remove();
                    }
                    
                    // Add rows if needed
                    for (let i = 2; i < existingEntry.postings.length; i++) {
                        addVoucherPostingRow();
                    }
                    
                    // Populate each posting
                    existingEntry.postings.forEach((posting, index) => {
                        const updatedRows = tbody.querySelectorAll('.posting-row');
                        const row = updatedRows[index];
                        
                        if (row) {
                            const codeInput = row.querySelector('.journal-account-code');
                            const nameInput = row.querySelector('.journal-account-name');
                            const subsidiaryInput = row.querySelector('.journal-subsidiary');
                            const debitInput = row.querySelector('.journal-debit');
                            const creditInput = row.querySelector('.journal-credit');
                            
                            if (codeInput) {
                                codeInput.value = posting.account_code || '';
                                codeInput.setAttribute('data-account-id', posting.account_id);
                            }
                            if (nameInput) {
                                nameInput.value = posting.account_name || '';
                            }
                            // Set subsidiary column visibility first (so enabled/disabled state is correct)
                            updateSubsidiaryColumnVisibility(row, posting.account_code || '');
                            // Then set the saved subsidiary value (after visibility so it isn't cleared)
                            if (subsidiaryInput) {
                                subsidiaryInput.value = (posting.subsidiary && String(posting.subsidiary).trim() !== '') ? String(posting.subsidiary).trim() : 'N/A';
                            }
                            if (posting.type === 'debit' && debitInput) {
                                debitInput.value = posting.amount.toFixed(2);
                            }
                            if (posting.type === 'credit' && creditInput) {
                                creditInput.value = posting.amount.toFixed(2);
                            }
                        }
                    });
                    
                    // Update balances after populating
                    setTimeout(() => {
                        updateJournalBalances();
                        console.log('Balances updated');
                    }, 50);
                }
            }, 100);
        }
}

// Account Code Autocomplete Handler
function handleAccountCodeInput(input) {
    const value = input.value.trim();
    const suggestionsDiv = input.nextElementSibling;
    
    if (value.length === 0) {
        suggestionsDiv.style.display = 'none';
        clearAccountData(input);
        return;
    }
    
    // Filter accounts by code (numbers only)
    const matches = currentAccounts.filter(account => 
        account.account_code && account.account_code.toString().includes(value)
    );
    
    if (matches.length > 0) {
        showSuggestions(suggestionsDiv, matches.map(account => ({
            display: `${account.account_code} - ${account.name}`,
            code: account.account_code,
            name: account.name,
            id: account.id
        })), (suggestion) => {
            input.value = suggestion.code;
            input.setAttribute('data-account-id', suggestion.id);
            
            // Auto-fill account name
            const row = input.closest('tr');
            const nameInput = row.querySelector('.journal-account-name');
            nameInput.value = suggestion.name;
            
            // Show/hide subsidiary column based on guide setting
            updateSubsidiaryColumnVisibility(row, suggestion.code);
            
            // Ensure subsidiary field is properly initialized
            const subsidiaryInput = row.querySelector('.journal-subsidiary');
            if (subsidiaryInput && isSubsidiaryGuideEnabled(suggestion.code)) {
                // If subsidiary guide is enabled, make sure it's an empty, active field
                subsidiaryInput.value = '';
                subsidiaryInput.disabled = false;
                subsidiaryInput.placeholder = '';
                subsidiaryInput.style.color = '';
                subsidiaryInput.style.backgroundColor = '';
                subsidiaryInput.style.fontStyle = '';
            }
            
            // Load subsidiaries for this account (await to ensure they're loaded)
            loadSubsidiariesForAccount(row, suggestion.code).then(() => {
                // Subsidiaries are now loaded and cached
            });
            
            suggestionsDiv.style.display = 'none';
            input.focus();
            updateJournalBalances();
        });
    } else {
        suggestionsDiv.style.display = 'none';
        clearAccountData(input);
    }
}

// Add blur event handling to hide suggestions when clicking outside
document.addEventListener('click', function(e) {
    // Hide all suggestion dropdowns when clicking outside
    document.querySelectorAll('.autocomplete-suggestions').forEach(div => {
        if (!div.contains(e.target) && !div.previousElementSibling.contains(e.target)) {
            div.style.display = 'none';
        }
    });
});

// Account Name Autocomplete Handler
function handleAccountNameInput(input) {
    const value = input.value.trim().toLowerCase();
    const suggestionsDiv = input.nextElementSibling;
    
    if (value.length === 0) {
        suggestionsDiv.style.display = 'none';
        clearAccountData(input);
        return;
    }
    
    // Filter accounts by name
    const matches = currentAccounts.filter(account => 
        account.name && account.name.toLowerCase().includes(value)
    );
    
    if (matches.length > 0) {
        showSuggestions(suggestionsDiv, matches.map(account => ({
            display: `${account.account_code} - ${account.name}`,
            code: account.account_code,
            name: account.name,
            id: account.id
        })), (suggestion) => {
            input.value = suggestion.name;
            
            // Auto-fill account code
            const row = input.closest('tr');
            const codeInput = row.querySelector('.journal-account-code');
            codeInput.value = suggestion.code;
            codeInput.setAttribute('data-account-id', suggestion.id);
            
            // Show/hide subsidiary column based on guide setting
            updateSubsidiaryColumnVisibility(row, suggestion.code);
            
            // Ensure subsidiary field is properly initialized
            const subsidiaryInput = row.querySelector('.journal-subsidiary');
            if (subsidiaryInput && isSubsidiaryGuideEnabled(suggestion.code)) {
                // If subsidiary guide is enabled, make sure it's an empty, active field
                subsidiaryInput.value = '';
                subsidiaryInput.disabled = false;
                subsidiaryInput.placeholder = '';
                subsidiaryInput.style.color = '';
                subsidiaryInput.style.backgroundColor = '';
                subsidiaryInput.style.fontStyle = '';
            }
            
            // Load subsidiaries for this account
            loadSubsidiariesForAccount(row, suggestion.code);
            
            suggestionsDiv.style.display = 'none';
            updateJournalBalances();
            runTaxAutoComputeOnBlur(null, suggestion.code);
        });
    } else {
        suggestionsDiv.style.display = 'none';
    }
}

// Payable Name Autocomplete Handler
async function handlePayableNameInput(input) {
    // Check if this was set from F1 list - if so, don't show suggestions
    if (input.getAttribute('data-from-f1-list') === 'true') {
        const suggestionsDiv = input.nextElementSibling;
        if (suggestionsDiv && suggestionsDiv.classList.contains('autocomplete-suggestions')) {
            suggestionsDiv.style.display = 'none';
        }
        return;
    }
    
    const rawValue = input.value.trim();
    const value = rawValue.toLowerCase();
    const suggestionsDiv = input.nextElementSibling;
    
    // Load customers if not already loaded
    if (currentCustomers.length === 0) {
        try {
            const response = await fetch('/api/customers');
            currentCustomers = await response.json();
        } catch (error) {
            console.error('Error loading customers:', error);
        }
    }
    
    if (value.length === 0) {
        if (suggestionsDiv) {
            suggestionsDiv.style.display = 'none';
        }
        return;
    }
    
    // Filter customers by name
    const matches = currentCustomers.filter(customer => 
        customer.name.toLowerCase().includes(value)
    );
    
    const suggestionItems = matches.map(customer => ({
        display: customer.name,
        value: customer.name,
        customer: customer,
        isAddNew: false
    }));
    
    // Always show "Add new" option when user has typed something
    suggestionItems.push({
        display: 'Add new',
        isAddNew: true,
        nameToAdd: rawValue  // pre-fill name in modal if user had typed something
    });
    
    showSuggestions(suggestionsDiv, suggestionItems, async (suggestion) => {
        if (suggestion.isAddNew) {
            showAddPayorPayeeModalFromVoucher(input, suggestionsDiv, suggestion.nameToAdd);
        } else {
            input.value = suggestion.value;
            suggestionsDiv.style.display = 'none';
            if (suggestion.customer) {
                handleCustomerSelectedForVoucher(suggestion.customer);
            }
        }
    });
}

// Close only the "Add payor/payee" overlay (keeps voucher modal open)
function closeAddPayorPayeeOverlay() {
    const overlay = document.getElementById('add-payor-payee-overlay');
    if (overlay) overlay.remove();
}

// Open overlay to add new payor/payee (Code + Name); on save, add to list and set payable name field. Voucher modal stays open.
function showAddPayorPayeeModalFromVoucher(payableInput, suggestionsDiv, prefillName) {
    const initialName = (prefillName && prefillName.trim()) ? prefillName.trim() : '';
    closeAddPayorPayeeOverlay();
    const overlay = document.createElement('div');
    overlay.id = 'add-payor-payee-overlay';
    overlay.style.cssText = 'position: fixed; top: 0; left: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.5); z-index: 10001; display: flex; justify-content: center; align-items: center;';
    const modalDiv = document.createElement('div');
    modalDiv.className = 'modal-content';
    modalDiv.style.cssText = 'background: var(--bg-card); padding: 24px; border-radius: 8px; max-width: 420px; width: 90%; box-shadow: 0 4px 20px rgba(0,0,0,0.15);';
    modalDiv.innerHTML = `
        <h2 style="margin: 0 0 20px 0; font-size: 18px; font-weight: 600;">Add new payor/payee</h2>
        <form id="form-add-payor-payee">
            <div class="form-group">
                <label>Code:</label>
                <input type="text" id="add-pp-code" placeholder="Optional code" autocomplete="off" style="width: 100%; padding: 8px 12px; margin-top: 4px;">
            </div>
            <div class="form-group" style="margin-top: 16px;">
                <label>Name:</label>
                <input type="text" id="add-pp-name" required placeholder="Enter name" value="${escapeHtml(initialName)}" autocomplete="off" style="width: 100%; padding: 8px 12px; margin-top: 4px;">
            </div>
            <div class="form-actions" style="margin-top: 24px; display: flex; gap: 10px; justify-content: flex-end;">
                <button type="button" class="btn btn-secondary" id="add-pp-cancel">Cancel</button>
                <button type="submit" class="btn btn-primary">Save</button>
            </div>
        </form>
    `;
    overlay.appendChild(modalDiv);
    overlay.addEventListener('click', (e) => { if (e.target === overlay) closeAddPayorPayeeOverlay(); });
    modalDiv.querySelector('#add-pp-cancel').addEventListener('click', closeAddPayorPayeeOverlay);
    document.body.appendChild(overlay);
    const form = document.getElementById('form-add-payor-payee');
    if (!form) return;
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const codeInput = document.getElementById('add-pp-code');
        const nameInput = document.getElementById('add-pp-name');
        const code = (codeInput && codeInput.value) ? codeInput.value.trim() : '';
        const name = (nameInput && nameInput.value) ? nameInput.value.trim() : '';
        if (!name) {
            alert('Name is required.');
            return;
        }
        try {
            const body = { name: name };
            if (code) body.code = code;
            const response = await fetch('/api/customers', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(body)
            });
            if (!response.ok) {
                const err = await response.json().catch(() => ({}));
                alert(err.error || 'Could not save payor/payee');
                return;
            }
            const data = await response.json();
            const newCustomer = { id: data.id, name: name, code: code || (data.code || '') };
            currentCustomers.push(newCustomer);
            if (payableInput) payableInput.value = name;
            if (suggestionsDiv) suggestionsDiv.style.display = 'none';
            closeAddPayorPayeeOverlay();
        } catch (e) {
            console.error('Error adding payor/payee:', e);
            alert('Could not save payor/payee. Please try again.');
        }
    });
}

function handlePayableNameKeydown(event, input) {
    handleAutocompleteKeydown(event, input);
}

// When a customer is selected in the payable name field,
// auto-populate the journal rows based on linked subsidiaries/accounts
async function handleCustomerSelectedForVoucher(customer) {
    // Auto-population feature removed - links feature is no longer available
    // This function is kept for backward compatibility but does nothing
    return;
}

// Populate journal posting rows from a subsidiary's linked accounts
async function populateJournalFromSubsidiary(subsidiaryId) {
    try {
        const tbody = document.getElementById('journal-postings');
        if (!tbody) return;
        
        const response = await fetch(`/api/subsidiaries/${subsidiaryId}/accounts`);
        if (!response.ok) {
            console.error('Failed to load subsidiary accounts');
            return;
        }
        const data = await response.json();
        const accounts = data.accounts || [];
        const subsidiaryName = data.name || '';
        
        if (accounts.length === 0) return;
        
        // Clear existing posting rows
        tbody.innerHTML = '';
        
        // Add a row for each linked account
        accounts.forEach(account => {
            addVoucherPostingRow();
            const rows = tbody.querySelectorAll('.posting-row');
            const row = rows[rows.length - 1]; // last added
            
            const codeInput = row.querySelector('.journal-account-code');
            const nameInput = row.querySelector('.journal-account-name');
            const subsidiaryInput = row.querySelector('.journal-subsidiary');
            
            if (codeInput) {
                codeInput.value = account.account_code || '';
                codeInput.setAttribute('data-account-id', account.id);
            }
            if (nameInput) {
                nameInput.value = account.name || '';
            }
            
            // Show subsidiary column if guide is enabled for this account
            updateSubsidiaryColumnVisibility(row, account.account_code || '');
            if (subsidiaryInput) {
                subsidiaryInput.value = subsidiaryName || 'N/A';
            }
        });
        
        // Recalculate balances and colspan
        updateJournalBalances();
        updateBalancesRowColspan();
    } catch (error) {
        console.error('Error populating journal from subsidiary:', error);
    }
}

// Subsidiary Autocomplete Handler - Now uses customers (payor/payee)
async function handleSubsidiaryInput(input) {
    const value = input.value.trim();
    const valueLower = value.toLowerCase();
    const suggestionsDiv = input.nextElementSibling;
    const row = input.closest('tr');
    const codeInput = row.querySelector('.journal-account-code');
    const accountCode = codeInput.value;
    const accountId = codeInput.getAttribute('data-account-id');
    
    if (value.length === 0 || !accountCode || !accountId) {
        suggestionsDiv.style.display = 'none';
        return;
    }
    
    // Check if subsidiary guide is enabled for this account
    if (!isSubsidiaryGuideEnabled(accountCode)) {
        suggestionsDiv.style.display = 'none';
        return;
    }
    
    // Load customers (now used as subsidiaries)
    try {
        const response = await fetch('/api/customers');
        const customers = await response.json();
        
        // Filter customers by name or code
        const matches = customers.filter(customer => {
            const nameMatch = customer.name && customer.name.toLowerCase().includes(valueLower);
            const codeMatch = customer.code && customer.code.toLowerCase().includes(valueLower);
            return nameMatch || codeMatch;
        });
        
        if (matches.length > 0) {
            showSuggestions(suggestionsDiv, matches.map(customer => ({
                display: `${customer.code || ''} - ${customer.name}`,
                value: customer.name,
                code: customer.code || '',
                customer: customer
            })), (suggestion) => {
                // Use customer name as subsidiary value
                input.value = suggestion.value;
                suggestionsDiv.style.display = 'none';
            });
        } else {
            suggestionsDiv.style.display = 'none';
        }
    } catch (error) {
        console.error('Error loading customers for subsidiary:', error);
        suggestionsDiv.style.display = 'none';
    }
}

// Keyboard navigation for autocomplete
function handleAccountCodeKeydown(event, input) {
    handleAutocompleteKeydown(event, input);
}

function handleAccountNameKeydown(event, input) {
    handleAutocompleteKeydown(event, input);
}

function handleSubsidiaryKeydown(event, input) {
    // Subsidiary field now uses customers - no need to create new ones
    // Just use standard autocomplete navigation
    handleAutocompleteKeydown(event, input);
}

function handleAutocompleteKeydown(event, input) {
    const suggestionsDiv = input.nextElementSibling;
    const suggestions = suggestionsDiv.querySelectorAll('.suggestion-item');
    
    if (event.key === 'ArrowDown') {
        event.preventDefault();
        const current = suggestionsDiv.querySelector('.suggestion-item.selected');
        if (current) {
            current.classList.remove('selected');
            const next = current.nextElementSibling || suggestions[0];
            next.classList.add('selected');
        } else if (suggestions.length > 0) {
            suggestions[0].classList.add('selected');
        }
    } else if (event.key === 'ArrowUp') {
        event.preventDefault();
        const current = suggestionsDiv.querySelector('.suggestion-item.selected');
        if (current) {
            current.classList.remove('selected');
            const prev = current.previousElementSibling || suggestions[suggestions.length - 1];
            prev.classList.add('selected');
        } else if (suggestions.length > 0) {
            suggestions[suggestions.length - 1].classList.add('selected');
        }
    } else if (event.key === 'Enter') {
        event.preventDefault();
        const selected = suggestionsDiv.querySelector('.suggestion-item.selected');
        if (selected) {
            selected.click();
        }
    } else if (event.key === 'Escape') {
        suggestionsDiv.style.display = 'none';
    }
}

// Helper functions
function showSuggestions(suggestionsDiv, suggestions, onSelect) {
    suggestionsDiv.innerHTML = suggestions.map((suggestion, index) => {
        const addNewClass = suggestion.isAddNew ? ' suggestion-item-addnew' : '';
        return `<div class="suggestion-item${addNewClass}" data-index="${index}">${escapeHtml(suggestion.display)}</div>`;
    }).join('');
    
    suggestionsDiv.querySelectorAll('.suggestion-item').forEach((item, index) => {
        item.addEventListener('mousedown', (e) => {
            e.preventDefault(); // Prevent input blur
            onSelect(suggestions[index]);
        });
        
        item.addEventListener('click', (e) => {
            e.preventDefault();
            onSelect(suggestions[index]);
        });
    });
    
    suggestionsDiv.style.display = 'block';
}

function clearAccountData(input) {
    const row = input.closest('tr');
    input.setAttribute('data-account-id', '');
    
    // Clear related fields if this is the code input
    if (input.classList.contains('journal-account-code')) {
        const nameInput = row.querySelector('.journal-account-name');
        const subsidiaryInput = row.querySelector('.journal-subsidiary');
        const subsidiaryCell = row.querySelector('.subsidiary-cell');
        const subsidiaryHeader = document.querySelector('.subsidiary-header');
        
        if (nameInput) nameInput.value = '';
        
        // Set subsidiary to N/A and disable it
        if (subsidiaryInput) {
            subsidiaryInput.value = 'N/A';
            subsidiaryInput.disabled = true;
            subsidiaryInput.placeholder = '';
            subsidiaryInput.style.color = '#999';
            subsidiaryInput.style.backgroundColor = '#f5f5f5';
            subsidiaryInput.style.fontStyle = 'italic';
        }
        
        // Check if we should hide the entire column after clearing
        setTimeout(() => {
            const hasAnySubsidiaryEnabled = checkIfAnyRowHasSubsidiary();
            if (hasAnySubsidiaryEnabled) {
                // Keep column visible but show N/A for this row
                if (subsidiaryHeader) subsidiaryHeader.style.display = '';
                if (subsidiaryCell) subsidiaryCell.style.display = '';
            } else {
                // Hide entire column if no rows need it
                if (subsidiaryHeader) subsidiaryHeader.style.display = 'none';
                document.querySelectorAll('.subsidiary-cell').forEach(cell => {
                    cell.style.display = 'none';
                });
            }
            // Update balances row colspan
            updateBalancesRowColspan();
        }, 10);
    }
}

// Cache for subsidiaries by account
let subsidiariesCache = {};

async function loadSubsidiariesForAccount(row, accountCode) {
    // Get account ID from the account code input
    const codeInput = row.querySelector('.journal-account-code');
    let accountId = codeInput ? codeInput.getAttribute('data-account-id') : null;
    
    if (!accountCode) {
        return;
    }
    
    // Check if already cached
    if (subsidiariesCache[accountCode]) {
        return;
    }
    
    // If account_id not available, try to get it from currentAccounts
    if (!accountId) {
        const account = currentAccounts.find(acc => acc.account_code == accountCode);
        if (account) {
            accountId = account.id;
            // Also set it on the input for future use
            if (codeInput) {
                codeInput.setAttribute('data-account-id', accountId);
            }
        }
    }
    
    if (!accountId) {
        console.warn('Account ID not found for account code:', accountCode);
        subsidiariesCache[accountCode] = []; // Cache empty to avoid repeated attempts
        return;
    }
    
    try {
        // Fetch subsidiaries from API
        const response = await fetch(`/api/accounts/${accountId}/subsidiaries`);
        if (response.ok) {
            const subsidiaries = await response.json();
            // Store in cache as array of names
            subsidiariesCache[accountCode] = subsidiaries.map(sub => sub.name);
            console.log(`Loaded ${subsidiaries.length} subsidiaries for account ${accountCode}`);
        } else {
            console.error('Failed to load subsidiaries:', response.status);
            subsidiariesCache[accountCode] = []; // Cache empty on error
        }
    } catch (error) {
        console.error('Error loading subsidiaries for account:', error);
        subsidiariesCache[accountCode] = []; // Set empty array on error
    }
}

function updateSubsidiaryColumnVisibility(row, accountCode) {
    const subsidiaryCell = row.querySelector('.subsidiary-cell');
    const subsidiaryInput = subsidiaryCell.querySelector('.journal-subsidiary');
    const subsidiaryHeader = document.querySelector('.subsidiary-header');
    const isGuideEnabled = isSubsidiaryGuideEnabled(accountCode);
    
    if (isGuideEnabled) {
        // This row needs subsidiary - show and enable input
        subsidiaryCell.style.display = '';
        if (subsidiaryHeader) subsidiaryHeader.style.display = '';
        
        subsidiaryInput.style.display = '';
        subsidiaryInput.disabled = false;
        subsidiaryInput.value = '';
        subsidiaryInput.placeholder = '';
        subsidiaryInput.style.color = '';
        subsidiaryInput.style.backgroundColor = '';
        subsidiaryInput.style.fontStyle = '';
    } else {
        // This row doesn't need subsidiary - show cell but with N/A
        subsidiaryCell.style.display = '';  // Show the cell
        subsidiaryInput.value = 'N/A';
        subsidiaryInput.disabled = true;
        subsidiaryInput.placeholder = '';
        subsidiaryInput.style.color = '#999';
        subsidiaryInput.style.backgroundColor = '#f5f5f5';
        subsidiaryInput.style.fontStyle = 'italic';
    }
    
    // Check if any row needs subsidiary column visible
    setTimeout(() => {
        const hasAnySubsidiaryEnabled = checkIfAnyRowHasSubsidiary();
        if (hasAnySubsidiaryEnabled) {
            // If any row has subsidiary enabled, show header and all cells
            if (subsidiaryHeader) subsidiaryHeader.style.display = '';
            // Make sure all rows show their subsidiary cells
            document.querySelectorAll('.subsidiary-cell').forEach(cell => {
                cell.style.display = '';
            });
        } else {
            // If no rows have subsidiary enabled, hide everything
            if (subsidiaryHeader) subsidiaryHeader.style.display = 'none';
            document.querySelectorAll('.subsidiary-cell').forEach(cell => {
                cell.style.display = 'none';
            });
        }
        // Update balances row colspan based on visibility
        updateBalancesRowColspan();
    }, 10);
}

function checkIfAnyRowHasSubsidiary() {
    const rows = document.querySelectorAll('#journal-postings .posting-row');
    for (let row of rows) {
        const codeInput = row.querySelector('.journal-account-code');
        if (codeInput && codeInput.value) {
            const accountCode = codeInput.value;
            if (isSubsidiaryGuideEnabled(accountCode)) {
                return true;
            }
        }
    }
    return false;
}

function updateBalancesRowColspan() {
    const balancesCell = document.querySelector('.balances-cell');
    const subsidiaryHeader = document.querySelector('.subsidiary-header');
    
    if (balancesCell) {
        // Check if subsidiary column is visible
        const isSubsidiaryVisible = subsidiaryHeader && subsidiaryHeader.style.display !== 'none';
        
        if (isSubsidiaryVisible) {
            balancesCell.setAttribute('colspan', '3'); // CODE + SUBSIDIARY + ACCOUNT TITLE
        } else {
            balancesCell.setAttribute('colspan', '2'); // CODE + ACCOUNT TITLE
        }
    }
}

function handleInputFocus(input) {
    // Trigger suggestions when input gets focus and has value
    if (input.value.trim().length > 0) {
        if (input.classList.contains('journal-account-code')) {
            handleAccountCodeInput(input);
        } else if (input.classList.contains('journal-account-name')) {
            handleAccountNameInput(input);
        } else if (input.classList.contains('journal-subsidiary')) {
            handleSubsidiaryInput(input);
        }
    }
}

// Legacy function kept for backward compatibility
function showSubsidiaryModal(accountId, accountCode, accountName) {
    const subsidiaries = getAccountSubsidiaries(accountCode);
    
    const content = `
        <div class="subsidiary-manager">
            <h3>${accountCode} - ${accountName}</h3>
            <p>Manage subsidiaries for this account:</p>
            
            <div class="subsidiary-form">
                <input type="text" id="new-subsidiary" placeholder="Enter subsidiary name (e.g., Employee Name)" style="width: 70%; padding: 8px; margin-right: 10px;">
                <button class="btn btn-primary" onclick="addSubsidiary('${accountCode}')">Add</button>
            </div>
            
            <div class="subsidiary-list" style="margin-top: 20px;">
                <h4>Current Subsidiaries:</h4>
                <div id="subsidiaries-container">
                    ${subsidiaries.length === 0 ? '<p style="color: var(--text-secondary);">No subsidiaries added yet.</p>' : 
                        subsidiaries.map(sub => `
                            <div class="subsidiary-item" style="display: flex; justify-content: space-between; align-items: center; padding: 8px; border: 1px solid var(--border-color); margin: 4px 0; border-radius: 4px;">
                                <span>${escapeHtml(sub)}</span>
                                <button class="btn btn-danger" onclick="removeSubsidiary('${accountCode}', '${escapeHtml(sub)}')" style="padding: 4px 8px; font-size: 12px;">Remove</button>
                            </div>
                        `).join('')
                    }
                </div>
            </div>
            
            <div class="form-actions" style="margin-top: 20px;">
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Close</button>
            </div>
        </div>
    `;
    
    createModal('Subsidiary Management', content);
}

function addSubsidiary(accountCode) {
    const input = document.getElementById('new-subsidiary');
    const subsidiaryName = input.value.trim();
    
    if (!subsidiaryName) {
        alert('Please enter a subsidiary name');
        return;
    }
    
    const subsidiaries = getAccountSubsidiaries(accountCode);
    if (subsidiaries.includes(subsidiaryName)) {
        alert('This subsidiary already exists');
        return;
    }
    
    subsidiaries.push(subsidiaryName);
    saveAccountSubsidiaries(accountCode, subsidiaries);
    
    // Refresh the modal
    input.value = '';
    refreshSubsidiaryList(accountCode);
}

function removeSubsidiary(accountCode, subsidiaryName) {
    if (!confirm(`Remove subsidiary "${subsidiaryName}"?`)) return;
    
    const subsidiaries = getAccountSubsidiaries(accountCode);
    const index = subsidiaries.indexOf(subsidiaryName);
    if (index > -1) {
        subsidiaries.splice(index, 1);
        saveAccountSubsidiaries(accountCode, subsidiaries);
        refreshSubsidiaryList(accountCode);
    }
}

function refreshSubsidiaryList(accountCode) {
    const subsidiaries = getAccountSubsidiaries(accountCode);
    const container = document.getElementById('subsidiaries-container');
    
    if (subsidiaries.length === 0) {
        container.innerHTML = '<p style="color: var(--text-secondary);">No subsidiaries added yet.</p>';
    } else {
        container.innerHTML = subsidiaries.map(sub => `
            <div class="subsidiary-item" style="display: flex; justify-content: space-between; align-items: center; padding: 8px; border: 1px solid var(--border-color); margin: 4px 0; border-radius: 4px;">
                <span>${escapeHtml(sub)}</span>
                <button class="btn btn-danger" onclick="removeSubsidiary('${accountCode}', '${escapeHtml(sub)}')" style="padding: 4px 8px; font-size: 12px;">Remove</button>
            </div>
        `).join('');
    }
}

function getAccountSubsidiaries(accountCode) {
    if (!accountCode) return [];
    // Return from cache if available, otherwise return empty array
    return subsidiariesCache[accountCode] || [];
}

function saveAccountSubsidiaries(accountCode, subsidiaries) {
    const allSubsidiaries = JSON.parse(localStorage.getItem('accountSubsidiaries') || '{}');
    allSubsidiaries[accountCode] = subsidiaries;
    localStorage.setItem('accountSubsidiaries', JSON.stringify(allSubsidiaries));
}

function handleAddNewSubsidiary(selectElement, accountCode) {
    const newSubsidiary = prompt('Enter new subsidiary name:');
    
    if (!newSubsidiary || !newSubsidiary.trim()) {
        // Reset to empty selection if cancelled
        selectElement.value = '';
        return;
    }
    
    const subsidiaryName = newSubsidiary.trim();
    const subsidiaries = getAccountSubsidiaries(accountCode);
    
    if (subsidiaries.includes(subsidiaryName)) {
        alert('This subsidiary already exists');
        selectElement.value = subsidiaryName; // Select the existing one
        return;
    }
    
    // Add new subsidiary
    subsidiaries.push(subsidiaryName);
    saveAccountSubsidiaries(accountCode, subsidiaries);
    
    // Update the dropdown with new option
    const newOption = document.createElement('option');
    newOption.value = subsidiaryName;
    newOption.textContent = subsidiaryName;
    
    // Insert before the "Add New..." option
    const addNewOption = selectElement.querySelector('option[value="__ADD_NEW__"]');
    selectElement.insertBefore(newOption, addNewOption);
    
    // Select the newly added subsidiary
    selectElement.value = subsidiaryName;
}

// Account code 10304 = Input Tax (12% VAT). When "Auto compute" is ON, debit = (sum of other debits) * 0.12/1.12.
const INPUT_TAX_ACCOUNT_CODE = '10304';
// Expanded WHT Payable: code -> percentage (credit = total debits * pct/100).
const WHT_ACCOUNT_PERCENT = { '20204': 1, '20205': 2, '20206': 5, '20207': 10, '20208': 15, '20210': 10, '20211': 8 };

function runInputTaxAutoCompute(opts) {
    opts = opts || {};
    const runInputTax = opts.runInputTax !== false;
    const runWHT = opts.runWHT !== false;

    const autoComputeEl = document.getElementById('input-tax-auto-compute');
    if (!autoComputeEl || !autoComputeEl.checked) return;
    const rows = document.querySelectorAll('#journal-postings .posting-row');

    if (runInputTax) {
        let sumDebitExclInputTax = 0;
        const nonInputTaxRows = [];
        let inputTaxDebitInput = null;
        rows.forEach(row => {
            const codeInput = row.querySelector('.journal-account-code');
            const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
            const debitInput = row.querySelector('.journal-debit');
            const debit = parseFloat(debitInput && debitInput.value ? debitInput.value : 0) || 0;
            if (code === INPUT_TAX_ACCOUNT_CODE) {
                inputTaxDebitInput = debitInput;
            } else {
                sumDebitExclInputTax += debit;
                nonInputTaxRows.push({ row, debitInput, currentDebit: debit });
            }
        });
        if (inputTaxDebitInput && sumDebitExclInputTax > 0) {
            const inputTaxValue = Math.round((sumDebitExclInputTax * 0.12 / 1.12) * 100) / 100;
            let needUpdate = false;
            nonInputTaxRows.forEach(({ debitInput, currentDebit }) => {
                const netDebit = Math.round((currentDebit / 1.12) * 100) / 100;
                const currentVal = parseFloat(debitInput.value) || 0;
                if (Math.abs(netDebit - currentVal) > 0.001) needUpdate = true;
            });
            const currentInputTax = parseFloat(inputTaxDebitInput.value) || 0;
            if (needUpdate || Math.abs(inputTaxValue - currentInputTax) > 0.001) {
                window._updatingInputTax10304 = true;
                nonInputTaxRows.forEach(({ debitInput, currentDebit }) => {
                    debitInput.setAttribute('data-gross-debit', String(currentDebit));
                    const netDebit = Math.round((currentDebit / 1.12) * 100) / 100;
                    debitInput.value = netDebit === 0 ? '' : netDebit.toFixed(2);
                });
                inputTaxDebitInput.value = inputTaxValue === 0 ? '' : inputTaxValue.toFixed(2);
            }
        }
    }

    if (runWHT) {
        let totalDebit = 0;
        let inputTaxDebit = 0;
        rows.forEach(row => {
            const codeInput = row.querySelector('.journal-account-code');
            const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
            const debitInput = row.querySelector('.journal-debit');
            const debit = parseFloat(debitInput && debitInput.value ? debitInput.value : 0) || 0;
            totalDebit += debit;
            if (code === INPUT_TAX_ACCOUNT_CODE) inputTaxDebit = debit;
        });
        // WHT base = total debits minus Input Tax (percentage is on the net amount, not including Input Tax)
        const totalDebitExclInputTax = Math.round((totalDebit - inputTaxDebit) * 100) / 100;
        let sumWHTCredits = 0;
        rows.forEach(row => {
            const codeInput = row.querySelector('.journal-account-code');
            const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
            const pct = WHT_ACCOUNT_PERCENT[code];
            if (pct == null) return;
            const creditInput = row.querySelector('.journal-credit');
            if (!creditInput) return;
            const whtCredit = Math.round((totalDebitExclInputTax * pct / 100) * 100) / 100;
            sumWHTCredits += whtCredit;
            const currentCredit = parseFloat(creditInput.value) || 0;
            if (Math.abs(whtCredit - currentCredit) > 0.001) {
                window._updatingInputTax10304 = true;
                creditInput.value = whtCredit === 0 ? '' : whtCredit.toFixed(2);
            }
        });

        // Balance the entry: set the single non-WHT credit row (e.g. Cash in Bank) to (total debits - WHT) so debits = credits.
        // Exclude Input Tax (10304) — that row is debit-only; the net payment goes in a separate row (e.g. Cash in Bank).
        if (sumWHTCredits > 0) {
            // Clear Input Tax row credit so the net payment is never shown there
            rows.forEach(row => {
                const codeInput = row.querySelector('.journal-account-code');
                const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
                if (code !== INPUT_TAX_ACCOUNT_CODE) return;
                const creditInput = row.querySelector('.journal-credit');
                if (creditInput && (creditInput.value || '').trim() !== '') {
                    window._updatingInputTax10304 = true;
                    creditInput.value = '';
                }
            });
            const nonWHTCreditRows = [];
            rows.forEach(row => {
                const codeInput = row.querySelector('.journal-account-code');
                const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
                if (!code || code === INPUT_TAX_ACCOUNT_CODE || WHT_ACCOUNT_PERCENT[code] != null) return;
                const creditInput = row.querySelector('.journal-credit');
                if (!creditInput) return;
                nonWHTCreditRows.push({ row, creditInput });
            });
            if (nonWHTCreditRows.length === 1) {
                const netCredit = Math.round((totalDebit - sumWHTCredits) * 100) / 100;
                const current = parseFloat(nonWHTCreditRows[0].creditInput.value) || 0;
                if (Math.abs(netCredit - current) > 0.001) {
                    window._updatingInputTax10304 = true;
                    nonWHTCreditRows[0].creditInput.value = netCredit === 0 ? '' : netCredit.toFixed(2);
                }
            }
        }
    }
}

// Store value on focus so we only run tax on blur when the value actually changed.
function recordTaxFieldFocus(el) {
    if (el && (el.classList.contains('journal-debit') || el.classList.contains('journal-credit') || el.classList.contains('journal-account-code'))) {
        el.dataset.taxFocusValue = el.value;
    }
}

// When user checks "Auto compute Input Tax (12%)", run the computation once so existing 10304/WHT rows fill.
function runTaxAutoComputeWhenCheckboxToggled(checkboxEl) {
    if (checkboxEl && checkboxEl.checked) {
        runTaxAutoComputeOnBlur(); // no args = run both Input Tax and WHT
    } else {
        updateJournalBalances(); // update totals when unchecked
    }
}

// Run tax auto-compute only when user leaves a field (blur) or when user picks an account from the list.
// Runs only the part that matches what they edited. Picking a WHT (percentage tax) does NOT run Input Tax.
// triggerEl: the input that lost focus. If omitted (e.g. from account list selection), use selectedCode.
// selectedCode: when called after picking an account (e.g. from dropdown), the account code that was picked.
function runTaxAutoComputeOnBlur(triggerEl, selectedCode) {
    const autoComputeEl = document.getElementById('input-tax-auto-compute');
    if (!autoComputeEl || !autoComputeEl.checked) return;

    // When called from list selection (selectedCode set): only run the part for that account
    if (selectedCode !== undefined && selectedCode !== null && !triggerEl) {
        const code = String(selectedCode).trim();
        let runInputTax = false;
        let runWHT = false;
        if (code === INPUT_TAX_ACCOUNT_CODE) runInputTax = true;
        else if (WHT_ACCOUNT_PERCENT[code] != null) runWHT = true;
        else runWHT = true; // e.g. Cash in Bank: run WHT so Cash credit is set to balance
        runInputTaxAutoCompute({ runInputTax, runWHT });
        updateJournalBalances();
        return;
    }

    // Only run tax when the value changed; otherwise just update totals once
    if (triggerEl && triggerEl.dataset.taxFocusValue !== undefined) {
        const cur = triggerEl.type === 'number' ? (parseFloat(triggerEl.value) || '') : String(triggerEl.value || '').trim();
        const prev = triggerEl.type === 'number' ? (parseFloat(triggerEl.dataset.taxFocusValue) || '') : String(triggerEl.dataset.taxFocusValue || '').trim();
        const same = triggerEl.type === 'number' ? (cur === prev || (isNaN(cur) && isNaN(prev))) : (cur === prev);
        delete triggerEl.dataset.taxFocusValue;
        if (same) {
            updateJournalBalances();
            return;
        }
    }

    let runInputTax = true;
    let runWHT = true;
    if (triggerEl) {
        if (triggerEl.classList.contains('journal-debit')) {
            // Only run Input Tax when blur is from the 10304 row's debit. So typing 100 in row 1 and tabbing out
            // does not convert it to 89.29+10.71 until they add the Input Tax row and blur from there.
            const row = triggerEl.closest('tr');
            const codeInput = row && row.querySelector('.journal-account-code');
            const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
            runInputTax = (code === INPUT_TAX_ACCOUNT_CODE);
            runWHT = true;
        } else if (triggerEl.classList.contains('journal-credit')) {
            runInputTax = false;
            runWHT = true;
        } else if (triggerEl.classList.contains('journal-account-code')) {
            const row = triggerEl.closest('tr');
            const codeInput = row && row.querySelector('.journal-account-code');
            const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
            if (code === INPUT_TAX_ACCOUNT_CODE) {
                runInputTax = true;
                runWHT = false;
            } else if (WHT_ACCOUNT_PERCENT[code] != null) {
                runInputTax = false;
                runWHT = true;
            }
        }
    }
    runInputTaxAutoCompute({ runInputTax, runWHT });
    updateJournalBalances();
}

function restoreGrossDebitsWhenInputTaxRemoved() {
    const rows = document.querySelectorAll('#journal-postings .posting-row');
    const has10304 = Array.from(rows).some(row => {
        const codeInput = row.querySelector('.journal-account-code');
        const code = (codeInput && codeInput.value) ? String(codeInput.value).trim() : '';
        return code === INPUT_TAX_ACCOUNT_CODE;
    });
    if (has10304) return;
    rows.forEach(row => {
        const debitInput = row.querySelector('.journal-debit');
        if (!debitInput) return;
        const gross = debitInput.getAttribute('data-gross-debit');
        if (gross !== null && gross !== '') {
            const g = parseFloat(gross);
            debitInput.value = g === 0 ? '' : g.toFixed(2);
            debitInput.removeAttribute('data-gross-debit');
        }
    });
}

function updateJournalBalances() {
    restoreGrossDebitsWhenInputTaxRemoved();

    const autoComputeEl = document.getElementById('input-tax-auto-compute');
    const autoComputeOn = autoComputeEl ? autoComputeEl.checked : false;

    if (window._updatingInputTax10304) {
        window._updatingInputTax10304 = false;
    }
    // Tax auto-compute is run only from runTaxAutoComputeOnBlur() when user leaves the field, never while typing

    let totalDebit = 0;
    let totalCredit = 0;
    document.querySelectorAll('#journal-postings .posting-row').forEach(row => {
        const debit = parseFloat(row.querySelector('.journal-debit').value) || 0;
        const credit = parseFloat(row.querySelector('.journal-credit').value) || 0;
        totalDebit += debit;
        totalCredit += credit;
    });

    const totalDebitEl = document.getElementById('total-debit');
    const totalCreditEl = document.getElementById('total-credit');
    if (totalDebitEl) totalDebitEl.textContent = formatCurrency(totalDebit);
    if (totalCreditEl) totalCreditEl.textContent = formatCurrency(totalCredit);

    updateBalancesRowColspan();

    const totalsRow = document.querySelector('.voucher-totals, .cv-totals');
    if (totalsRow) {
        if (Math.abs(totalDebit - totalCredit) > 0.01) {
            totalsRow.style.background = '#fef2f2';
            totalsRow.style.color = '#dc2626';
        } else {
            totalsRow.style.background = '#f0fdf4';
            totalsRow.style.color = '#059669';
        }
    }
}

function updateAmountWordsFromFigures(inputEl) {
    const amountWordsField = document.getElementById('amount-words');
    if (!amountWordsField) return;
    const num = parseFloat(inputEl.value) || 0;
    amountWordsField.value = num > 0 ? numberToWords(num).toUpperCase() : '';
}

function numberToWords(num) {
    if (num === 0) return 'zero pesos';
    
    // Split into pesos and centavos
    const pesos = Math.floor(num);
    const centavos = Math.round((num - pesos) * 100);
    
    const ones = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine'];
    const teens = ['ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen', 'seventeen', 'eighteen', 'nineteen'];
    const tens = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety'];
    const thousands = ['', 'thousand', 'million', 'billion'];
    
    function convertHundreds(n) {
        let result = '';
        if (n >= 100) {
            result += ones[Math.floor(n / 100)] + ' hundred ';
            n %= 100;
        }
        if (n >= 20) {
            result += tens[Math.floor(n / 10)] + ' ';
            n %= 10;
        } else if (n >= 10) {
            result += teens[n - 10] + ' ';
            n = 0;
        }
        if (n > 0) {
            result += ones[n] + ' ';
        }
        return result.trim();
    }
    
    function convertNumber(number) {
        if (number === 0) return '';
        if (number < 1000) {
            return convertHundreds(number);
        }
        
        let result = '';
        let thousandIndex = 0;
        let tempNum = number;
        
        while (tempNum > 0) {
            if (tempNum % 1000 !== 0) {
                result = convertHundreds(tempNum % 1000) + ' ' + thousands[thousandIndex] + ' ' + result;
            }
            tempNum = Math.floor(tempNum / 1000);
            thousandIndex++;
        }
        
        return result.trim();
    }
    
    let result = '';
    
    // Convert pesos
    if (pesos > 0) {
        const pesosWords = convertNumber(pesos);
        result += pesosWords + (pesos === 1 ? ' peso' : ' pesos');
    }
    
    // Convert centavos
    if (centavos > 0) {
        if (pesos > 0) result += ' and ';
        const centavosWords = convertNumber(centavos);
        result += centavosWords + (centavos === 1 ? ' centavo' : ' centavos');
    }
    
    // If no pesos, just say "zero pesos"
    if (pesos === 0 && centavos === 0) {
        result = 'zero pesos';
    } else if (pesos === 0) {
        result += ' only';
    }
    
    return result;
}

function addVoucherPostingRow() {
    const tbody = document.getElementById('journal-postings');
    const row = document.createElement('tr');
    row.className = 'posting-row';
    
    // Check if subsidiary column should be visible
    const hasAnySubsidiaryEnabled = checkIfAnyRowHasSubsidiary();
    const subsidiaryDisplay = hasAnySubsidiaryEnabled ? '' : 'none';
    
    row.innerHTML = `
        <td style="position: relative;">
            <input type="text" class="journal-account-code" placeholder="Code" oninput="handleAccountCodeInput(this)" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" onkeydown="handleAccountCodeKeydown(event, this)" onfocus="handleInputFocus(this); recordTaxFieldFocus(this)" data-account-id="" autocomplete="off">
            <div class="autocomplete-suggestions" style="display: none;"></div>
        </td>
        <td class="subsidiary-cell" style="position: relative; display: ${subsidiaryDisplay};">
            <input type="text" class="journal-subsidiary" placeholder="" oninput="handleSubsidiaryInput(this)" onkeydown="handleSubsidiaryKeydown(event, this)" onfocus="handleInputFocus(this)" autocomplete="off" value="N/A" disabled style="color: var(--text-muted); background-color: var(--bg-elevated); font-style: italic;">
            <div class="autocomplete-suggestions" style="display: none;"></div>
        </td>
        <td style="position: relative;">
            <input type="text" class="journal-account-name" placeholder="Account Title" oninput="handleAccountNameInput(this)" onkeydown="handleAccountNameKeydown(event, this)" onfocus="handleInputFocus(this)" autocomplete="off">
            <div class="autocomplete-suggestions" style="display: none;"></div>
        </td>
        <td>
            <input type="number" class="journal-debit" step="0.01" min="0" onfocus="recordTaxFieldFocus(this)" oninput="updateJournalBalances()" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" placeholder="">
        </td>
        <td>
            <input type="number" class="journal-credit" step="0.01" min="0" onfocus="recordTaxFieldFocus(this)" oninput="updateJournalBalances()" onchange="updateJournalBalances()" onblur="runTaxAutoComputeOnBlur(this)" placeholder="">
        </td>
        <td>
            <button type="button" class="remove-btn" onclick="removePostingRow(this)">×</button>
        </td>
    `;
    tbody.appendChild(row);
    
    // Update balances row colspan when new row is added
    updateBalancesRowColspan();
}

function removePostingRow(btn) {
    const row = btn.closest('tr');
    if (document.querySelectorAll('#journal-postings .posting-row').length > 1) {
        row.remove();
        updateJournalBalances();
    } else {
        alert('At least one row is required');
    }
}

// ==================== TRANSACTIONS ====================

let allTransactionsData = [];
let currentDisplayedPostings = []; // flattened postings for export/print

async function loadTransactions() {
    try {
        const dateFromEl = document.getElementById('gl-date-from');
        const dateToEl = document.getElementById('gl-date-to');
        const dateFrom = dateFromEl?.value?.trim() || '';
        const dateTo = dateToEl?.value?.trim() || '';
        let url = '/api/transactions';
        const params = new URLSearchParams();
        if (dateFrom) params.set('date_from', dateFrom);
        if (dateTo) params.set('date_to', dateTo);
        if (params.toString()) url += '?' + params.toString();
        const response = await fetch(url);
        const transactions = await response.json();
        
        const container = document.getElementById('transactions-list');
        container.innerHTML = '';
        
        if (transactions.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No transactions yet.</p>';
            return;
        }
        
        // Store transactions data globally for filtering
        allTransactionsData = transactions;
        
        // Build account code filter dropdown
        const accountCodes = new Set();
        transactions.forEach(txn => {
            txn.postings.forEach(p => {
                if (p.account_code) {
                    accountCodes.add(p.account_code);
                }
            });
        });
        
        // Sort account codes (lowest to highest)
        const sortedCodes = Array.from(accountCodes).sort((a, b) => {
            const numA = isNaN(a) ? 0 : parseFloat(a);
            const numB = isNaN(b) ? 0 : parseFloat(b);
            if (!isNaN(a) && !isNaN(b)) {
                return numA - numB; // Lowest to highest
            }
            return String(a).localeCompare(String(b));
        });
        
        // Populate account code filter
        const filterSelect = document.getElementById('filter-account-code');
        if (filterSelect) {
            filterSelect.innerHTML = '<option value="">All Account Codes</option>';
            sortedCodes.forEach(code => {
                const option = document.createElement('option');
                option.value = code;
                option.textContent = code;
                filterSelect.appendChild(option);
            });
        }
        // Populate payee/payor filter from current data (updates when account filter changes)
        updatePayeePayorFilterOptions(transactions);
        
        // Display transactions
        displayTransactions(transactions);
    } catch (error) {
        console.error('Error loading transactions:', error);
    }
}

function updatePayeePayorFilterOptions(transactions) {
    const payeeMap = new Map();
    transactions.forEach(txn => {
        const pn = (txn.payable_name || '').trim();
        const pc = (txn.payee_code || '').trim();
        if (!pn) return;
        const key = pn.toLowerCase();
        if (!payeeMap.has(key)) {
            payeeMap.set(key, { name: pn, code: pc });
        } else {
            const existing = payeeMap.get(key);
            if (pc && !existing.code) existing.code = pc;
        }
    });
    const sortedPayees = Array.from(payeeMap.values())
        .sort((a, b) => (a.code || '').localeCompare(b.code || '', undefined, { sensitivity: 'base' }) || a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
    const payeeSelect = document.getElementById('filter-payee-payor');
    if (payeeSelect) {
        const currentVal = payeeSelect.value;
        payeeSelect.innerHTML = '<option value="">All Payee/Payor</option>';
        sortedPayees.forEach(({ name, code }) => {
            const option = document.createElement('option');
            option.value = name;
            option.textContent = (code ? code + ' - ' : '') + name;
            payeeSelect.appendChild(option);
        });
        if (currentVal && payeeMap.has(currentVal.toLowerCase())) {
            payeeSelect.value = currentVal;
        } else {
            payeeSelect.value = '';
        }
    }
}

function filterTransactions() {
    const accountSelect = document.getElementById('filter-account-code');
    const payeeSelect = document.getElementById('filter-payee-payor');
    const docNumberInput = document.getElementById('filter-doc-number');
    const selectedCode = accountSelect ? accountSelect.value : '';
    const docSearch = (docNumberInput && docNumberInput.value) ? docNumberInput.value.trim().toLowerCase() : '';
    let data = allTransactionsData;
    if (selectedCode) {
        data = data.map(txn => ({
            ...txn,
            postings: txn.postings.filter(p => p.account_code === selectedCode)
        })).filter(txn => txn.postings.length > 0);
    }
    if (docSearch) {
        data = data.filter(txn => {
            const ref = (txn.reference || '').toString().trim().toLowerCase();
            return ref.indexOf(docSearch) !== -1;
        });
    }
    updatePayeePayorFilterOptions(data);
    const selectedPayee = payeeSelect ? payeeSelect.value : '';
    if (selectedPayee) {
        const sel = selectedPayee.toLowerCase().trim();
        data = data.filter(txn => (txn.payable_name || '').trim().toLowerCase() === sel);
    }
    displayTransactions(data);
}

function displayTransactions(transactions) {
    const container = document.getElementById('transactions-list');
    container.innerHTML = '';
    
    if (transactions.length === 0) {
        container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No transactions found.</p>';
        return;
    }
    
    // Flatten all postings from all transactions
    let allPostings = [];
    currentDisplayedPostings = [];
    transactions.forEach(txn => {
        txn.postings.forEach(p => {
            allPostings.push({
                account_code: p.account_code || '',
                account_name: p.account_name || '',
                subsidiary: p.subsidiary || '',
                debit_amount: p.debit_amount || 0,
                credit_amount: p.credit_amount || 0,
                transaction_date: txn.date,
                transaction_desc: txn.description,
                transaction_id: txn.id,
                payable_name: txn.payable_name || '',
                reference: txn.reference || ''
            });
        });
    });
    currentDisplayedPostings = [...allPostings];
    
    // Sort by account_code from lowest to highest
    allPostings.sort((a, b) => {
        const codeA = a.account_code || '0';
        const codeB = b.account_code || '0';
        const numA = isNaN(codeA) ? 0 : parseFloat(codeA);
        const numB = isNaN(codeB) ? 0 : parseFloat(codeB);
        if (!isNaN(codeA) && !isNaN(codeB)) {
            return numA - numB;
        }
        if (!isNaN(codeA)) return -1;
        if (!isNaN(codeB)) return 1;
        return String(codeA).localeCompare(String(codeB));
    });

    // When user filtered by one account: show account as header and replace ACCOUNT CODE / ACC TITLE with SUBSIDIARY
    const uniqueCodes = [...new Set(allPostings.map(p => (p.account_code || '').trim()).filter(Boolean))];
    const singleAccount = (uniqueCodes.length === 1 && allPostings.length > 0)
        ? { code: uniqueCodes[0], name: allPostings[0].account_name || '' }
        : null;

    if (singleAccount) {
        const headerDiv = document.createElement('div');
        headerDiv.className = 'gl-account-header';
        headerDiv.style.cssText = 'margin-bottom: 12px; padding: 10px 14px; background: var(--bg-elevated, #f1f5f9); border-radius: 8px; font-size: 15px; font-weight: 600;';
        headerDiv.innerHTML = `<i class="fa-solid fa-book"></i> Account: ${escapeHtml(singleAccount.code)} - ${escapeHtml(singleAccount.name)}`;
        container.appendChild(headerDiv);
    }

    // Create table: single-account view = DATE, REFERENCE, SUBSIDIARY, PAYEE/PAYOR, DESCRIPTION, DEBIT, CREDIT, BALANCE
    const table = document.createElement('table');
    table.className = 'users-table' + (singleAccount ? ' gl-table-single-account' : '');
    if (singleAccount) {
        table.innerHTML = `
            <thead>
                <tr>
                    <th>DATE</th>
                    <th>REFERENCE</th>
                    <th>SUBSIDIARY</th>
                    <th>PAYEE/PAYOR</th>
                    <th>DESCRIPTION</th>
                    <th>DEBIT</th>
                    <th>CREDIT</th>
                    <th>BALANCE</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
    } else {
        table.innerHTML = `
            <thead>
                <tr>
                    <th>DATE</th>
                    <th>REFERENCE</th>
                    <th>ACCOUNT CODE</th>
                    <th>ACC TITLE</th>
                    <th>PAYEE/PAYOR</th>
                    <th>DESCRIPTION</th>
                    <th>DEBIT</th>
                    <th>CREDIT</th>
                    <th>BALANCE</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
    }

    const tbody = table.querySelector('tbody');
    let runningBalance = 0;
    let totalDebit = 0;
    let totalCredit = 0;

    const subsidiaryDisplay = (p) => {
        const s = (p.subsidiary && String(p.subsidiary).trim()) || '';
        return (s !== '' && s.toUpperCase() !== 'N/A') ? s : '';
    };

    allPostings.forEach(p => {
        const debitAmount = parseFloat(p.debit_amount) || 0;
        const creditAmount = parseFloat(p.credit_amount) || 0;
        runningBalance += debitAmount - creditAmount;
        totalDebit += debitAmount;
        totalCredit += creditAmount;

        const docNumber = (p.reference && String(p.reference).trim()) || `CV-${String(p.transaction_id).padStart(3, '0')}`;
        const balanceColor = runningBalance >= 0 ? '#059669' : '#dc2626';

        const row = document.createElement('tr');
        if (singleAccount) {
            row.innerHTML = `
                <td>${formatDate(p.transaction_date)}</td>
                <td>${escapeHtml(docNumber)}</td>
                <td>${escapeHtml(subsidiaryDisplay(p))}</td>
                <td>${escapeHtml(p.payable_name || '-')}</td>
                <td style="max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(p.transaction_desc || '')}">${escapeHtml(p.transaction_desc || '')}</td>
                <td style="text-align: right; color: ${debitAmount > 0 ? '#dc2626' : '#1a1a1a'}; font-weight: 600;">
                    ${debitAmount > 0 ? formatCurrency(debitAmount) : '-'}
                </td>
                <td style="text-align: right; color: ${creditAmount > 0 ? '#059669' : '#1a1a1a'}; font-weight: 600;">
                    ${creditAmount > 0 ? formatCurrency(creditAmount) : '-'}
                </td>
                <td style="text-align: right; color: ${balanceColor}; font-weight: 600;">
                    ${formatCurrency(runningBalance)}
                </td>
            `;
        } else {
            row.innerHTML = `
                <td>${formatDate(p.transaction_date)}</td>
                <td>${escapeHtml(docNumber)}</td>
                <td><strong>${escapeHtml(p.account_code || '-')}</strong></td>
                <td>${escapeHtml(p.account_name || '-')}</td>
                <td>${escapeHtml(p.payable_name || '-')}</td>
                <td style="max-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="${escapeHtml(p.transaction_desc || '')}">${escapeHtml(p.transaction_desc || '')}</td>
                <td style="text-align: right; color: ${debitAmount > 0 ? '#dc2626' : '#1a1a1a'}; font-weight: 600;">
                    ${debitAmount > 0 ? formatCurrency(debitAmount) : '-'}
                </td>
                <td style="text-align: right; color: ${creditAmount > 0 ? '#059669' : '#1a1a1a'}; font-weight: 600;">
                    ${creditAmount > 0 ? formatCurrency(creditAmount) : '-'}
                </td>
                <td style="text-align: right; color: ${balanceColor}; font-weight: 600;">
                    ${formatCurrency(runningBalance)}
                </td>
            `;
        }
        tbody.appendChild(row);
    });

    const totalBalance = totalDebit - totalCredit;
    const totalBalanceColor = totalBalance >= 0 ? '#059669' : '#dc2626';
    const totalRow = document.createElement('tr');
    totalRow.style.cssText = 'background: #f8fafc; font-weight: 700; border-top: 2px solid #e2e8f0;';
    const totalColspan = singleAccount ? 5 : 6;
    totalRow.innerHTML = `
        <td colspan="${totalColspan}" style="text-align: right; padding: 12px;">TOTAL</td>
        <td style="text-align: right; color: #dc2626; padding: 12px;">${formatCurrency(totalDebit)}</td>
        <td style="text-align: right; color: #059669; padding: 12px;">${formatCurrency(totalCredit)}</td>
        <td style="text-align: right; color: ${totalBalanceColor}; padding: 12px;">${formatCurrency(totalBalance)}</td>
    `;
    tbody.appendChild(totalRow);

    container.appendChild(table);
}

function exportGeneralLedgerToExcel() {
    if (!currentDisplayedPostings || currentDisplayedPostings.length === 0) {
        alert('No data to export.');
        return;
    }
    const uniqueCodes = [...new Set(currentDisplayedPostings.map(p => (p.account_code || '').trim()).filter(Boolean))];
    const singleAccount = uniqueCodes.length === 1;
    const headers = singleAccount
        ? ['DATE', 'REFERENCE', 'SUBSIDIARY', 'PAYEE/PAYOR', 'DESCRIPTION', 'DEBIT', 'CREDIT']
        : ['DATE', 'REFERENCE', 'ACCOUNT CODE', 'ACC TITLE', 'PAYEE/PAYOR', 'DESCRIPTION', 'DEBIT', 'CREDIT'];
    const rows = [headers];
    let runningBalance = 0;
    const subDisp = (p) => {
        const s = (p.subsidiary && String(p.subsidiary).trim()) || '';
        return (s !== '' && s.toUpperCase() !== 'N/A') ? s : '';
    };
    currentDisplayedPostings.forEach(p => {
        const debit = parseFloat(p.debit_amount) || 0;
        const credit = parseFloat(p.credit_amount) || 0;
        runningBalance += debit - credit;
        const docNumber = (p.reference && String(p.reference).trim()) || `CV-${String(p.transaction_id).padStart(3, '0')}`;
        if (singleAccount) {
            rows.push([
                (p.transaction_date || '').split('T')[0],
                docNumber,
                subDisp(p),
                p.payable_name || '',
                p.transaction_desc || '',
                debit > 0 ? debit.toFixed(2) : '',
                credit > 0 ? credit.toFixed(2) : ''
            ]);
        } else {
            rows.push([
                (p.transaction_date || '').split('T')[0],
                docNumber,
                p.account_code || '',
                p.account_name || '',
                p.payable_name || '',
                p.transaction_desc || '',
                debit > 0 ? debit.toFixed(2) : '',
                credit > 0 ? credit.toFixed(2) : ''
            ]);
        }
    });
    const csv = rows.map(r => r.map(c => {
        const s = String(c);
        if (s.includes(',') || s.includes('"') || s.includes('\n')) return '"' + s.replace(/"/g, '""') + '"';
        return s;
    }).join(',')).join('\n');
    const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'General_Ledger_' + (new Date().toISOString().slice(0, 10)) + '.csv';
    a.click();
    URL.revokeObjectURL(a.href);
}

function printGeneralLedger() {
    const container = document.getElementById('transactions-list');
    if (!container || !container.querySelector('table')) {
        alert('No data to print.');
        return;
    }
    const companyName = document.querySelector('.company-name')?.textContent?.trim() || 'General Ledger';
    const dateFrom = document.getElementById('gl-date-from')?.value || '';
    const dateTo = document.getElementById('gl-date-to')?.value || '';
    const period = (dateFrom || dateTo) ? `Period: ${dateFrom || '...'} to ${dateTo || '...'}` : 'All dates';

    const origTable = container.querySelector('table');
    const table = origTable.cloneNode(true);
    const thead = table.querySelector('thead tr');
    if (thead) {
        const ths = thead.querySelectorAll('th');
        if (ths[1]) ths[1].textContent = 'Ref';
        // Do not overwrite 3rd column: it is "SUBSIDIARY" when single account, "ACCOUNT CODE" when all accounts
    }
    const colCount = table.querySelector('thead tr') ? table.querySelector('thead tr').querySelectorAll('th').length : 9;
    const colgroup = document.createElement('colgroup');
    if (colCount === 8) {
        colgroup.innerHTML = '<col style="width:10%"><col style="width:9%"><col style="width:12%"><col style="width:18%"><col style="width:22%"><col style="width:11%"><col style="width:8%"><col style="width:10%">';
    } else {
        colgroup.innerHTML = '<col style="width:10%"><col style="width:9%"><col style="width:6%"><col style="width:18%"><col style="width:22%"><col style="width:15%"><col style="width:9%"><col style="width:8%"><col style="width:9%">';
    }
    table.insertBefore(colgroup, table.firstChild);

    const printWin = window.open('', '_blank');
    printWin.document.write(`
        <!DOCTYPE html><html><head><meta charset="UTF-8"><title>General Ledger</title>
        <style>
            body{font-family:Arial,sans-serif;font-size:11px;margin:16px;}
            .gl-print-header{margin-bottom:0;}
            .gl-print-gap{margin-top:1in;min-height:0;}
            .meta{color:#555;margin-bottom:4px;font-size:11px;}
            table.gl-print-table{width:100%;border-collapse:collapse;table-layout:fixed;font-size:10px;}
            .gl-print-table th,.gl-print-table td{border:1px solid #333;padding:4px 6px;text-align:left;vertical-align:top;}
            .gl-print-table th{background:#e8e8e8;font-weight:600;}
            .gl-print-table .num{text-align:right;}
            .gl-print-table td:nth-child(7),.gl-print-table td:nth-child(8),.gl-print-table td:nth-child(9){text-align:right;}
            .gl-print-table td:nth-child(1),.gl-print-table td:nth-child(2),.gl-print-table td:nth-child(3){white-space:nowrap;}
.gl-print-table td:nth-child(6){font-size:9px;line-height:1.2;white-space:normal !important;overflow:visible !important;}
            @media print{body{margin:0;} .no-print{display:none;}}
        </style></head><body>
        <div class="gl-print-header">
            <h2 style="margin:0 0 4px 0;font-size:16px;">General Ledger - ${escapeHtml(companyName)}</h2>
            <div class="meta">${escapeHtml(period)} • Printed ${new Date().toLocaleString('en-PH')}</div>
        </div>
        <div class="gl-print-gap"></div>
        <table class="gl-print-table">${table.innerHTML}</table>
        </body></html>`);
    printWin.document.close();
    printWin.onload = () => { printWin.print(); printWin.close(); };
}

// ==================== REPORTS ====================

let reportChartInstances = [];

function destroyReportCharts() {
    reportChartInstances.forEach(ch => { if (ch && ch.destroy) ch.destroy(); });
    reportChartInstances = [];
}

function renderReportChart(canvasId, config) {
    if (typeof Chart === 'undefined') return null;
    const canvas = document.getElementById(canvasId);
    if (!canvas) return null;
    const ctx = canvas.getContext('2d');
    const ch = new Chart(ctx, config);
    reportChartInstances.push(ch);
    return ch;
}

window.showReport = async function(reportType, params) {
    window._lastReportType = reportType;
    window._lastReportParams = params || {};
    const container = document.getElementById('report-content');
    const filtersEl = document.getElementById('report-filters');
    const generatedEl = document.getElementById('report-generated');
    if (!container) return;
    destroyReportCharts();
    document.querySelectorAll('.report-tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.report === reportType);
    });
    container.innerHTML = '<div class="report-loading">Loading...</div>';
    if (filtersEl) filtersEl.innerHTML = '';
    const genTime = () => { const d = new Date(); return d.toLocaleString('en-PH', { dateStyle: 'short', timeStyle: 'short' }); };
    if (generatedEl) generatedEl.textContent = '';

    function buildQueryString(p) {
        if (!p || typeof p !== 'object') return '';
        const parts = [];
        if (p.as_of_date) parts.push('as_of_date=' + encodeURIComponent(p.as_of_date));
        if (p.start_date) parts.push('start_date=' + encodeURIComponent(p.start_date));
        if (p.end_date) parts.push('end_date=' + encodeURIComponent(p.end_date));
        return parts.length ? '?' + parts.join('&') : '';
    }

    try {
        let response, data;
        
        switch(reportType) {
            case 'overview': {
                if (filtersEl) filtersEl.innerHTML = '';
                const [tbRes, plRes, bsRes, ubRes] = await Promise.all([
                    fetch('/api/reports/trial-balance'),
                    fetch('/api/reports/income-statement'),
                    fetch('/api/reports/balance-sheet'),
                    fetch('/api/reports/unbalanced-entries')
                ]);
                const tb = tbRes.ok ? await tbRes.json() : {};
                const pl = plRes.ok ? await plRes.json() : {};
                const bs = bsRes.ok ? await bsRes.json() : {};
                const unbalancedList = ubRes.ok ? await ubRes.json() : [];
                const td = tb.total_debits || 0, tc = tb.total_credits || 0;
                const ti = pl.total_income || 0, te = pl.total_expenses || 0, ni = pl.net_income || 0;
                const ta = bs.total_assets || 0, tl = bs.total_liabilities || 0, eq = bs.total_equity || 0;
                const accCount = (tb.accounts || []).length;
                const variance = Math.abs(td - tc);
                const expRatio = ti > 0 ? ((te / ti) * 100).toFixed(1) : '-';
                const insights = [];
                if (tb.balanced) {
                    insights.push(`${iconHtml('circle-check')} Trial Balance is balanced. Debits equal credits.`);
                } else {
                    insights.push(`${iconHtml('triangle-exclamation')} Trial Balance variance: ${formatCurrency(variance)}. Review entries.`);
                }
                if (ni >= 0 && ti > 0) {
                    insights.push(`${iconHtml('circle-check')} Net income positive: ${formatCurrency(ni)} (${((ni/ti)*100).toFixed(1)}% of income)`);
                } else if (ni < 0) {
                    insights.push(`${iconHtml('triangle-exclamation')} Net loss: ${formatCurrency(ni)}. Expenses exceed income.`);
                }
                if (bs.balanced) {
                    insights.push(`${iconHtml('circle-check')} Balance Sheet balanced. Assets = Liabilities + Equity.`);
                } else {
                    insights.push(`${iconHtml('triangle-exclamation')} Balance Sheet unbalanced. Investigate retained earnings or prior periods.`);
                }
                container.innerHTML = `
                    <div class="report-header-bar">
                        <h3><i class="fa-solid fa-chart-pie"></i> Financial overview</h3>
                        <span class="report-header-meta">${accCount} accounts • Generated ${genTime()}</span>
                    </div>
                    <div class="report-overview-grid">
                        <div class="report-overview-card">
                            <h4><i class="fa-solid fa-scale-balanced"></i> Trial Balance</h4>
                            <div class="report-overview-metrics">
                                <div class="report-overview-metric"><span>Total Debits</span><strong>${formatCurrency(td)}</strong></div>
                                <div class="report-overview-metric"><span>Total Credits</span><strong>${formatCurrency(tc)}</strong></div>
                                <div class="report-overview-metric"><span>Accounts</span><strong>${accCount}</strong></div>
                                <div class="report-overview-metric ${variance > 0 ? 'negative' : ''}"><span>Variance</span><strong>${formatCurrency(variance)}</strong></div>
                            </div>
                            <div class="report-overview-status ${tb.balanced ? 'ok' : 'warn'}">${tb.balanced ? `${iconHtml('circle-check')} Balanced` : `${iconHtml('triangle-exclamation')} Not balanced`}</div>
                            ${(td > 0 || tc > 0) ? '<div class="report-overview-chart"><canvas id="chart-ov-tb"></canvas></div>' : ''}
                        </div>
                        <div class="report-overview-card">
                            <h4><i class="fa-solid fa-chart-line"></i> Income Statement</h4>
                            <div class="report-overview-metrics">
                                <div class="report-overview-metric"><span>Income</span><strong class="pos">${formatCurrency(ti)}</strong></div>
                                <div class="report-overview-metric"><span>Expenses</span><strong class="neg">${formatCurrency(te)}</strong></div>
                                <div class="report-overview-metric"><span>Net Income</span><strong class="${ni >= 0 ? 'pos' : 'neg'}">${formatCurrency(ni)}</strong></div>
                                <div class="report-overview-metric"><span>Expense Ratio</span><strong>${expRatio}%</strong></div>
                            </div>
                            ${(ti > 0 || te > 0) ? '<div class="report-overview-chart"><canvas id="chart-ov-pl"></canvas></div>' : ''}
                        </div>
                        <div class="report-overview-card">
                            <h4><i class="fa-solid fa-file-lines"></i> Balance Sheet</h4>
                            <div class="report-overview-metrics">
                                <div class="report-overview-metric"><span>Assets</span><strong>${formatCurrency(ta)}</strong></div>
                                <div class="report-overview-metric"><span>Liabilities</span><strong>${formatCurrency(tl)}</strong></div>
                                <div class="report-overview-metric"><span>Equity</span><strong class="${eq >= 0 ? 'pos' : 'neg'}">${formatCurrency(eq)}</strong></div>
                                <div class="report-overview-metric"><span>L+E</span><strong>${formatCurrency(tl + eq)}</strong></div>
                            </div>
                            <div class="report-overview-status ${bs.balanced ? 'ok' : 'warn'}">${bs.balanced ? `${iconHtml('circle-check')} Balanced` : `${iconHtml('triangle-exclamation')} Not balanced`}</div>
                            ${(Math.abs(ta) > 0 || Math.abs(tl) > 0 || Math.abs(eq) > 0) ? '<div class="report-overview-chart"><canvas id="chart-ov-bs"></canvas></div>' : ''}
                        </div>
                    </div>
                    <div class="report-insights">
                        <h4>Key Insights</h4>
                        <ul>${insights.map(i => '<li>' + i + '</li>').join('')}</ul>
                    </div>
                    ${unbalancedList.length > 0 ? `
                    <div class="report-section-title" style="color: var(--danger);"><i class="fa-solid fa-circle-exclamation"></i> Unbalanced vouchers (${unbalancedList.length})</div>
                    <p style="margin-bottom: 12px; color: var(--text-secondary); font-size: 14px;">These entries have debits ≠ credits. Click to open the book and locate the voucher.</p>
                    <div class="unbalanced-entries-list">
                        ${unbalancedList.map(u => {
                            const docLabel = { 'CV': 'Disbursement Book', 'OR': 'Receipts Book', 'PO': 'Purchases Book', 'JV': 'Journal Book', 'SI': 'Sales Book' }[u.document_type] || u.document_type;
                            const ref = u.reference || (u.document_type + '-' + u.id);
                            return `<div class="unbalanced-entry-row">
                                <span class="unbalanced-ref">${escapeHtml(ref)}</span>
                                <span class="unbalanced-variance">${formatCurrency(u.variance)} variance</span>
                                <span class="unbalanced-date">${u.date ? formatDate(u.date) : ''}</span>
                                <button type="button" class="btn btn-sm btn-primary" onclick="goToUnbalancedVoucher('${u.document_type}', ${u.id})">Open ${escapeHtml(docLabel)}</button>
                            </div>`;
                        }).join('')}
                    </div>
                    ` : ''}
                    <div class="report-section-title">Quick Actions</div>
                    <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                        <button class="btn btn-primary" onclick="showReport('trial-balance')">View Trial Balance</button>
                        <button class="btn btn-secondary" onclick="showReport('income-statement')">View Income Statement</button>
                        <button class="btn btn-secondary" onclick="showReport('balance-sheet')">View Balance Sheet</button>
                    </div>
                `;
                if (generatedEl) generatedEl.textContent = 'Generated ' + genTime();
                if (typeof Chart !== 'undefined') {
                    setTimeout(() => {
                        if ((td > 0 || tc > 0) && document.getElementById('chart-ov-tb')) {
                            renderReportChart('chart-ov-tb', {
                                type: 'bar', data: { labels: ['Debits','Credits'], datasets: [{ data: [td,tc], backgroundColor: ['#3b82f6','#10b981'] }] },
                                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
                            });
                        }
                        if ((ti > 0 || te > 0) && document.getElementById('chart-ov-pl')) {
                            renderReportChart('chart-ov-pl', {
                                type: 'doughnut', data: { labels: ['Income','Expenses'], datasets: [{ data: [ti, te], backgroundColor: ['#10b981','#ef4444'] }] },
                                options: { responsive: true, maintainAspectRatio: false }
                            });
                        }
                        const bsData = [Math.abs(ta), Math.abs(tl), Math.abs(eq)].filter(v => v > 0);
                        if (bsData.length > 0 && document.getElementById('chart-ov-bs')) {
                            renderReportChart('chart-ov-bs', {
                                type: 'doughnut', data: { labels: ['Assets','Liab','Equity'], datasets: [{ data: bsData, backgroundColor: ['#3b82f6','#f59e0b','#10b981'] }] },
                                options: { responsive: true, maintainAspectRatio: false }
                            });
                        }
                    }, 50);
                }
                break;
            }
            case 'trial-balance': {
                if (filtersEl) filtersEl.innerHTML = `<label>As of:</label><input type="date" id="report-as-of-date" value="${(params && params.as_of_date) || ''}"><button class="btn btn-secondary" onclick="showReport('trial-balance', { as_of_date: document.getElementById('report-as-of-date').value || undefined })">Apply</button><span class="filter-hint">Blank = latest</span>`;
                const qs = buildQueryString(params);
                response = await fetch('/api/reports/trial-balance' + qs);
                if (!response.ok) throw new Error('Failed to load trial balance');
                data = await response.json();
                const totalDebits = data.total_debits || 0;
                const totalCredits = data.total_credits || 0;
                const accCount = (data.accounts || []).length;
                const variance = Math.abs(totalDebits - totalCredits);
                if (generatedEl) generatedEl.textContent = (data.as_of_date ? 'As of ' + data.as_of_date + ' • ' : '') + 'Generated ' + genTime();
                container.innerHTML = `
                    <div class="report-header-bar">
                        <h3><i class="fa-solid fa-scale-balanced"></i> Trial Balance</h3>
                        <div class="report-header-actions">
                            <button class="btn btn-secondary" onclick="window.print()">
                                <i class="fa-solid fa-print"></i>
                                Print
                            </button>
                        </div>
                    </div>
                    <div class="report-kpi-strip">
                        <div class="report-kpi-pill"><div class="kpi-val">${formatCurrency(totalDebits)}</div><div class="kpi-lbl">Total Debits</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val">${formatCurrency(totalCredits)}</div><div class="kpi-lbl">Total Credits</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val">${accCount}</div><div class="kpi-lbl">Accounts</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${variance > 0 ? 'neg' : ''}">${formatCurrency(variance)}</div><div class="kpi-lbl">Variance</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${data.balanced ? 'pos' : 'neg'}">${data.balanced ? `${iconHtml('circle-check')} Balanced` : `${iconHtml('triangle-exclamation')} Not balanced`}</div><div class="kpi-lbl">Status</div></div>
                    </div>
                    ${(totalDebits > 0 || totalCredits > 0) ? `<div class="report-main-grid"><div class="report-chart-box"><h4>Debit vs Credit</h4><div class="chart-wrap"><canvas id="chart-tb-debit-credit"></canvas></div></div><div class="report-chart-box"><h4>Account distribution</h4><div class="chart-wrap"><canvas id="chart-tb-dist"></canvas></div></div></div>` : ''}
                    <div class="report-insights">
                        <h4>Key Findings</h4>
                        <ul><li>${data.balanced ? `${iconHtml('circle-check')} Books are balanced. Debits (${formatCurrency(totalDebits)}) equal credits (${formatCurrency(totalCredits)}).` : `${iconHtml('triangle-exclamation')} Variance of ${formatCurrency(variance)} detected. Verify posting entries.`}</li><li>${iconHtml('layer-group')} ${accCount} account(s) with activity.</li></ul>
                    </div>
                    <div class="report-section-title">Account Details</div>
                    <table class="report-table-compact">
                        <thead><tr><th>Account</th><th class="num">Debit</th><th class="num">Credit</th></tr></thead>
                        <tbody>
                            ${data.accounts && data.accounts.length > 0 ? data.accounts.map(a => `<tr><td>${escapeHtml(a.account_code || '')} ${escapeHtml(a.account_name)}</td><td class="num">${formatCurrency(a.debit || 0)}</td><td class="num">${formatCurrency(a.credit || 0)}</td></tr>`).join('') : '<tr><td colspan="3" style="text-align:center;color:#64748b;">No accounts with balances</td></tr>'}
                            <tr class="total-row"><td><strong>Total</strong></td><td class="num"><strong>${formatCurrency(totalDebits)}</strong></td><td class="num"><strong>${formatCurrency(totalCredits)}</strong></td></tr>
                        </tbody>
                    </table>
                    <p style="margin-top:10px;"><span class="report-status-badge ${data.balanced ? 'ok' : 'err'}">${data.balanced ? `${iconHtml('circle-check')} Balanced` : `${iconHtml('triangle-exclamation')} Not balanced`}</span></p>
                `;
                if ((totalDebits > 0 || totalCredits > 0) && typeof Chart !== 'undefined') {
                    setTimeout(() => {
                        renderReportChart('chart-tb-debit-credit', {
                            type: 'bar', data: { labels: ['Debits','Credits'], datasets: [{ data: [totalDebits,totalCredits], backgroundColor: ['#3b82f6','#10b981'] }] },
                            options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
                        });
                        const accs = data.accounts || [];
                        if (accs.length > 0 && document.getElementById('chart-tb-dist')) {
                            const lbls = accs.map(a => (a.account_code || '') + ' ' + (a.account_name || '')).map(s => s.length > 15 ? s.slice(0,12)+'…' : s);
                            const vals = accs.map(a => (a.debit || 0) + (a.credit || 0));
                            renderReportChart('chart-tb-dist', {
                                type: 'doughnut', data: { labels: lbls, datasets: [{ data: vals, backgroundColor: ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899'] }] },
                                options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right', labels: { boxWidth: 10 } } } }
                            });
                        }
                    }, 50);
                }
                break;
            }
            case 'income-statement': {
                const start = (params && params.start_date) || '', end = (params && params.end_date) || '';
                if (filtersEl) filtersEl.innerHTML = `<label>From:</label><input type="date" id="report-start-date" value="${start}"><label>To:</label><input type="date" id="report-end-date" value="${end}"><button class="btn btn-secondary" onclick="showReport('income-statement', { start_date: document.getElementById('report-start-date').value || undefined, end_date: document.getElementById('report-end-date').value || undefined })">Apply</button><span class="filter-hint">Blank = all time</span>`;
                const plQs = buildQueryString(params);
                response = await fetch('/api/reports/income-statement' + plQs);
                if (!response.ok) throw new Error('Failed to load income statement');
                data = await response.json();
                
                let incomeRows = (data.income && data.income.length > 0) ? data.income.map(i => `<tr><td class="indent">${escapeHtml(i.name)}</td><td class="num">${formatCurrency(i.amount)}</td></tr>`).join('') : '<tr><td colspan="2" class="indent" style="color:#64748b">No income</td></tr>';
                let expenseRows = (data.expenses && data.expenses.length > 0) ? data.expenses.map(e => `<tr><td class="indent">${escapeHtml(e.name)}</td><td class="num">${formatCurrency(e.amount)}</td></tr>`).join('') : '<tr><td colspan="2" class="indent" style="color:#64748b">No expenses</td></tr>';
                
                const netIncome = data.net_income || 0;
                const totalIncome = data.total_income || 0;
                const totalExpenses = data.total_expenses || 0;
                const netIncomeColor = netIncome >= 0 ? '#059669' : '#dc2626';
                const expRatio = totalIncome > 0 ? ((totalExpenses/totalIncome)*100).toFixed(1) : '-';
                const margin = totalIncome > 0 ? ((netIncome/totalIncome)*100).toFixed(1) : '-';
                if (generatedEl) generatedEl.textContent = (data.start_date || data.end_date ? (data.start_date||'...') + ' to ' + (data.end_date||'...') + ' • ' : '') + 'Generated ' + genTime();
                container.innerHTML = `
                    <div class="report-header-bar">
                        <h3><i class="fa-solid fa-chart-line"></i> Income Statement</h3>
                        <div class="report-header-actions">
                            <button class="btn btn-secondary" onclick="window.print()">
                                <i class="fa-solid fa-print"></i>
                                Print
                            </button>
                        </div>
                    </div>
                    <div class="report-kpi-strip">
                        <div class="report-kpi-pill"><div class="kpi-val pos">${formatCurrency(totalIncome)}</div><div class="kpi-lbl">Income</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val neg">${formatCurrency(totalExpenses)}</div><div class="kpi-lbl">Expenses</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${netIncome >= 0 ? 'pos' : 'neg'}">${formatCurrency(netIncome)}</div><div class="kpi-lbl">Net Income</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val">${expRatio}%</div><div class="kpi-lbl">Expense Ratio</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${netIncome >= 0 ? 'pos' : 'neg'}">${margin}%</div><div class="kpi-lbl">Margin</div></div>
                    </div>
                    ${(totalIncome > 0 || totalExpenses > 0) ? `<div class="report-main-grid"><div class="report-chart-box"><h4>Income vs Expenses</h4><div class="chart-wrap"><canvas id="chart-pl-comparison"></canvas></div></div><div class="report-chart-box"><h4>Composition</h4><div class="chart-wrap"><canvas id="chart-pl-composition"></canvas></div></div></div>` : ''}
                    <div class="report-insights">
                        <h4>Key Findings</h4>
                        <ul>
                            <li>${netIncome >= 0 ? `${iconHtml('circle-check')} Net income of ${formatCurrency(netIncome)}${totalIncome > 0 ? ` (${margin}% margin)` : ''}` : `${iconHtml('triangle-exclamation')} Net loss of ${formatCurrency(Math.abs(netIncome))}`}</li>
                            <li>${iconHtml('chart-pie')} Expense ratio: ${expRatio}% of income</li>
                        </ul>
                    </div>
                    <div class="report-section-title">Account Details</div>
                    <table class="report-table-compact">
                        <thead><tr><th>Account</th><th class="num">Amount</th></tr></thead>
                        <tbody>
                            <tr class="section-row"><td colspan="2">Income</td></tr>
                            ${incomeRows}
                            <tr class="total-row"><td><strong>Total Income</strong></td><td class="num"><strong>${formatCurrency(data.total_income || 0)}</strong></td></tr>
                            <tr class="section-row"><td colspan="2">Expenses</td></tr>
                            ${expenseRows}
                            <tr class="total-row"><td><strong>Total Expenses</strong></td><td class="num"><strong>${formatCurrency(data.total_expenses || 0)}</strong></td></tr>
                            <tr class="total-row" style="border-top:2px solid var(--border-color);"><td><strong>Net Income</strong></td><td class="num" style="color:${netIncomeColor}"><strong>${formatCurrency(netIncome)}</strong></td></tr>
                        </tbody>
                    </table>
                `;
                if ((totalIncome > 0 || totalExpenses > 0) && typeof Chart !== 'undefined') {
                    setTimeout(() => {
                        const plData = [totalIncome, totalExpenses].filter(v => v > 0);
                        if (plData.length > 0) {
                            renderReportChart('chart-pl-comparison', {
                                type: 'bar',
                                data: {
                                    labels: ['Income', 'Expenses'],
                                    datasets: [{
                                        label: 'Amount',
                                        data: [totalIncome, totalExpenses],
                                        backgroundColor: ['#10b981', '#ef4444'],
                                        borderColor: ['#059669', '#dc2626'],
                                        borderWidth: 1
                                    }]
                                },
                                options: {
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    plugins: { legend: { display: false } },
                                    scales: { y: { beginAtZero: true, ticks: { callback: v => formatCurrency(v) } } }
                                }
                            });
                            const labels = [];
                            const amounts = [];
                            (data.income || []).forEach(i => { if (i.amount > 0) { labels.push(i.name); amounts.push(i.amount); } });
                            (data.expenses || []).forEach(e => { if (e.amount > 0) { labels.push(e.name); amounts.push(e.amount); } });
                            if (amounts.length > 0) {
                                renderReportChart('chart-pl-composition', {
                                    type: 'doughnut',
                                    data: {
                                        labels: labels.length > 8 ? labels.slice(0, 7).concat(['Other']) : labels,
                                        datasets: [{
                                            data: amounts.length > 8 ? amounts.slice(0, 7).concat([amounts.slice(7).reduce((a,b)=>a+b,0)]) : amounts,
                                            backgroundColor: ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#06b6d4','#94a3b8'],
                                            borderWidth: 1
                                        }]
                                    },
                                    options: {
                                        responsive: true,
                                        maintainAspectRatio: false,
                                        plugins: { legend: { position: 'right' } }
                                    }
                                });
                            }
                        }
                    }, 50);
                }
                break;
            }
                
            case 'balance-sheet': {
                const asOf = (params && params.as_of_date) || '';
                if (filtersEl) filtersEl.innerHTML = `<label>As of:</label><input type="date" id="report-bs-as-of-date" value="${asOf}"><button class="btn btn-secondary" onclick="showReport('balance-sheet', { as_of_date: document.getElementById('report-bs-as-of-date').value || undefined })">Apply</button><span class="filter-hint">Blank = latest</span>`;
                const bsQs = buildQueryString(params);
                response = await fetch('/api/reports/balance-sheet' + bsQs);
                if (!response.ok) throw new Error('Failed to load balance sheet');
                data = await response.json();
                
                let assetRows = (data.assets && data.assets.length > 0) ? data.assets.map(a => `<tr><td class="indent">${escapeHtml(a.name)}</td><td class="num">${formatCurrency(a.amount)}</td></tr>`).join('') : '<tr><td colspan="2" class="indent" style="color:#64748b">No assets</td></tr>';
                let liabilityRows = (data.liabilities && data.liabilities.length > 0) ? data.liabilities.map(l => `<tr><td class="indent">${escapeHtml(l.name)}</td><td class="num">${formatCurrency(l.amount)}</td></tr>`).join('') : '<tr><td colspan="2" class="indent" style="color:#64748b">No liabilities</td></tr>';
                let equityRows = (data.equity && data.equity.length > 0) ? data.equity.map(e => `<tr><td class="indent">${escapeHtml(e.name)}</td><td class="num">${formatCurrency(e.amount)}</td></tr>`).join('') : '<tr><td colspan="2" class="indent" style="color:#64748b">No equity</td></tr>';
                
                const totalAssets = data.total_assets || 0;
                const totalLiabilities = data.total_liabilities || 0;
                const totalEquity = data.total_equity || 0;
                const totalLiabAndEquity = totalLiabilities + totalEquity;
                const hasChartData = Math.abs(totalAssets) > 0 || Math.abs(totalLiabilities) > 0 || Math.abs(totalEquity) > 0;
                const assetCount = (data.assets || []).length;
                const liabCount = (data.liabilities || []).length;
                const equityCount = (data.equity || []).length;
                if (generatedEl) generatedEl.textContent = (data.as_of_date ? 'As of ' + data.as_of_date + ' • ' : '') + 'Generated ' + genTime();
                container.innerHTML = `
                    <div class="report-header-bar">
                        <h3><i class="fa-solid fa-file-lines"></i> Balance Sheet</h3>
                        <div class="report-header-actions">
                            <button class="btn btn-secondary" onclick="window.print()">
                                <i class="fa-solid fa-print"></i>
                                Print
                            </button>
                        </div>
                    </div>
                    <div class="report-kpi-strip">
                        <div class="report-kpi-pill"><div class="kpi-val ${totalAssets >= 0 ? '' : 'neg'}">${formatCurrency(totalAssets)}</div><div class="kpi-lbl">Assets</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${totalLiabilities >= 0 ? '' : 'neg'}">${formatCurrency(totalLiabilities)}</div><div class="kpi-lbl">Liabilities</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${totalEquity >= 0 ? 'pos' : 'neg'}">${formatCurrency(totalEquity)}</div><div class="kpi-lbl">Equity</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val">${formatCurrency(totalLiabAndEquity)}</div><div class="kpi-lbl">L + E</div></div>
                        <div class="report-kpi-pill"><div class="kpi-val ${data.balanced ? 'pos' : 'neg'}">${data.balanced ? `${iconHtml('circle-check')} Balanced` : `${iconHtml('triangle-exclamation')} Not balanced`}</div><div class="kpi-lbl">Status</div></div>
                    </div>
                    ${hasChartData ? `<div class="report-main-grid"><div class="report-chart-box"><h4>Assets vs Liab & Equity</h4><div class="chart-wrap"><canvas id="chart-bs-breakdown"></canvas></div></div><div class="report-chart-box"><h4>Composition</h4><div class="chart-wrap"><canvas id="chart-bs-composition"></canvas></div></div></div>` : ''}
                    <div class="report-insights">
                        <h4>Key Findings</h4>
                        <ul>
                            <li>${data.balanced ? `${iconHtml('circle-check')} Balance Sheet balanced. Assets (${formatCurrency(totalAssets)}) = Liabilities & Equity (${formatCurrency(totalLiabAndEquity)}).` : `${iconHtml('triangle-exclamation')} Unbalanced. Variance: ${formatCurrency(Math.abs(totalAssets - totalLiabAndEquity))}.`}</li>
                            <li>${iconHtml('layer-group')} Mix: ${assetCount} assets • ${liabCount} liabilities • ${equityCount} equity accounts.</li>
                        </ul>
                    </div>
                    <div class="report-section-title">Account Details</div>
                    <table class="report-table-compact">
                        <thead><tr><th>Account</th><th class="num">Amount</th></tr></thead>
                        <tbody>
                            <tr class="section-row"><td colspan="2">Assets</td></tr>
                            ${assetRows}
                            <tr class="total-row"><td><strong>Total Assets</strong></td><td class="num"><strong>${formatCurrency(totalAssets)}</strong></td></tr>
                            <tr class="section-row"><td colspan="2">Liabilities</td></tr>
                            ${liabilityRows}
                            <tr class="total-row"><td><strong>Total Liabilities</strong></td><td class="num"><strong>${formatCurrency(totalLiabilities)}</strong></td></tr>
                            <tr class="section-row"><td colspan="2">Equity</td></tr>
                            ${equityRows}
                            <tr class="total-row"><td><strong>Total Equity</strong></td><td class="num"><strong>${formatCurrency(totalEquity)}</strong></td></tr>
                            <tr class="total-row" style="border-top:2px solid var(--border-color);"><td><strong>Total Liabilities & Equity</strong></td><td class="num"><strong>${formatCurrency(totalLiabAndEquity)}</strong></td></tr>
                        </tbody>
                    </table>
                    <p style="margin-top:10px;"><span class="report-status-badge ${data.balanced ? 'ok' : 'err'}">${data.balanced ? `${iconHtml('circle-check')} Balanced` : `${iconHtml('triangle-exclamation')} Not balanced`}</span> Assets = L+E: ${formatCurrency(totalAssets)} vs ${formatCurrency(totalLiabAndEquity)}</p>
                `;
                if (hasChartData && typeof Chart !== 'undefined') {
                    setTimeout(() => {
                        const bsLabels = [];
                        const bsData = [];
                        const bsColors = [];
                        if (Math.abs(totalAssets) > 0) { bsLabels.push('Assets'); bsData.push(Math.abs(totalAssets)); bsColors.push('#3b82f6'); }
                        if (Math.abs(totalLiabilities) > 0) { bsLabels.push('Liabilities'); bsData.push(Math.abs(totalLiabilities)); bsColors.push('#f59e0b'); }
                        if (Math.abs(totalEquity) > 0) { bsLabels.push('Equity'); bsData.push(Math.abs(totalEquity)); bsColors.push('#10b981'); }
                        if (bsData.length > 0) {
                            renderReportChart('chart-bs-breakdown', {
                                type: 'bar',
                                data: {
                                    labels: bsLabels,
                                    datasets: [{
                                        label: 'Amount',
                                        data: bsData,
                                        backgroundColor: bsColors,
                                        borderColor: bsColors.map(c => c),
                                        borderWidth: 1
                                    }]
                                },
                                options: {
                                    responsive: true,
                                    maintainAspectRatio: false,
                                    plugins: { legend: { display: false } },
                                    scales: { y: { beginAtZero: true, ticks: { callback: v => formatCurrency(v) } } }
                                }
                            });
                            const compLabels = [];
                            const compData = [];
                            (data.assets || []).forEach(a => { compLabels.push(a.name); compData.push(Math.abs(a.amount)); });
                            (data.liabilities || []).forEach(l => { compLabels.push(l.name); compData.push(Math.abs(l.amount)); });
                            (data.equity || []).forEach(e => { compLabels.push(e.name); compData.push(Math.abs(e.amount)); });
                            if (compData.length > 0) {
                                renderReportChart('chart-bs-composition', {
                                    type: 'doughnut',
                                    data: {
                                        labels: compLabels.length > 8 ? compLabels.slice(0, 7).concat(['Other']) : compLabels,
                                        datasets: [{
                                            data: compData.length > 8 ? compData.slice(0, 7).concat([compData.slice(7).reduce((a,b)=>a+b,0)]) : compData,
                                            backgroundColor: ['#3b82f6','#10b981','#f59e0b','#ef4444','#8b5cf6','#ec4899','#06b6d4','#94a3b8'],
                                            borderWidth: 1
                                        }]
                                    },
                                    options: {
                                        responsive: true,
                                        maintainAspectRatio: false,
                                        plugins: { legend: { position: 'right' } }
                                    }
                                });
                            }
                        }
                    }, 50);
                }
                break;
            }
                
            case 'account-ledger':
                if (filtersEl) filtersEl.innerHTML = '';
                loadAccounts().then(() => {
                    const select = document.createElement('select');
                    select.style.cssText = 'padding:8px 12px;font-size:13px;border-radius:6px;min-width:280px;';
                    select.innerHTML = '<option value="">Select account...</option>' + currentAccounts.map(a => `<option value="${a.id}">${escapeHtml(a.account_code || '')} ${escapeHtml(a.name)}</option>`).join('');
                    select.onchange = async () => {
                        if (select.value) {
                            const resp = await fetch(`/api/reports/account-ledger/${select.value}`);
                            const ledger = await resp.json();
                            const entries = ledger.entries || [];
                            if (generatedEl) generatedEl.textContent = 'Generated ' + genTime();
                            // Account code/name only in header so user knows which account they chose; table has Subsidiary column (no account code in table)
                            const accountHeader = (ledger.account_code || '') + ' - ' + (ledger.account_name || '');
                            const subsidiaryDisplay = (e) => {
                                const s = (e.subsidiary && String(e.subsidiary).trim()) || '';
                                return (s !== '' && s.toUpperCase() !== 'N/A') ? escapeHtml(s) : '';
                            };
                            const rowHtml = entries.length > 0 ? entries.map(e => `<tr><td>${formatDate(e.date)}</td><td>${escapeHtml(e.reference||'')}</td><td>${subsidiaryDisplay(e)}</td><td>${escapeHtml(e.description||'')}</td><td>${e.type}</td><td class="num" style="color:${e.amount>=0?'#059669':'#dc2626'}">${formatCurrency(e.amount)}</td><td class="num">${formatCurrency(e.balance)}</td></tr>`).join('') : '<tr><td colspan="7" style="text-align:center;color:#64748b">No entries</td></tr>';
                            container.innerHTML = `
                                <div class="report-header-bar">
                                    <h3><i class="fa-solid fa-book"></i> Account: ${escapeHtml(accountHeader)}</h3>
                                    <button class="btn btn-secondary" onclick="window.print()">
                                        <i class="fa-solid fa-print"></i>
                                        Print
                                    </button>
                                </div>
                                <div class="report-kpi-strip">
                                    <div class="report-kpi-pill"><div class="kpi-val ${(ledger.current_balance || 0) >= 0 ? 'pos' : 'neg'}">${formatCurrency(ledger.current_balance || 0)}</div><div class="kpi-lbl">Current Balance</div></div>
                                    <div class="report-kpi-pill"><div class="kpi-val">${entries.length}</div><div class="kpi-lbl">Entries</div></div>
                                </div>
                                <div class="report-section-title">Transaction History</div>
                                <table class="report-table-compact">
                                    <thead><tr><th>Date</th><th>Ref</th><th>Subsidiary</th><th>Description</th><th>Type</th><th class="num">Amount</th><th class="num">Balance</th></tr></thead>
                                    <tbody>${rowHtml}</tbody>
                                </table>
                            `;
                        }
                    };
                    container.innerHTML = '<div class="report-header-bar"><h3><i class="fa-solid fa-book"></i> Account Ledger</h3></div><p style="margin:12px 0;font-size:13px;color:#64748b">Select an account to view transaction history:</p>';
                    container.appendChild(select);
                });
                return;
        }
    } catch (error) {
        container.innerHTML = '<p>Error loading report: ' + error.message + '</p>';
    }
}

// ==================== MODAL HELPERS ====================

function createModal(title, content, buttons = []) {
    const container = document.getElementById('modal-container');
    
    // Build buttons HTML if buttons are provided
    let buttonsHTML = '';
    if (buttons && buttons.length > 0) {
        buttonsHTML = '<div class="modal-buttons" style="margin-top: 20px; display: flex; gap: 10px; justify-content: flex-end;">';
        buttons.forEach((btn, index) => {
            // Handle function references or string onclick handlers
            let onclickHandler = '';
            if (typeof btn.onclick === 'function') {
                // Store function reference and call it via a wrapper
                const funcName = `modalBtnHandler_${Date.now()}_${index}`;
                window[funcName] = btn.onclick;
                onclickHandler = `onclick="window.${funcName}(); delete window.${funcName};"`;
            } else if (btn.onclick) {
                onclickHandler = `onclick="${btn.onclick}"`;
            }
            buttonsHTML += `<button class="btn ${btn.class || 'btn-secondary'}" ${onclickHandler}>${btn.text || 'OK'}</button>`;
        });
        buttonsHTML += '</div>';
    }
    
    container.innerHTML = `
        <div class="modal" id="main-modal">
            <div class="modal-content">
                <span class="close" onclick="closeModal()">&times;</span>
                <h2>${title}</h2>
                ${content}
                ${buttonsHTML}
            </div>
        </div>
    `;
    document.getElementById('main-modal').style.display = 'block';
    return document.getElementById('main-modal');
}

function closeModal() {
    const modal = document.getElementById('main-modal');
    if (modal) modal.style.display = 'none';
    document.getElementById('modal-container').innerHTML = '';
}

// Separate function to close only the list modal overlay
function closeListModal() {
    const listModal = document.getElementById('list-modal-overlay');
    if (listModal) {
        listModal.remove();
    } else {
        // Fallback to regular closeModal if it's using the main modal
        const modal = document.getElementById('main-modal');
        if (modal) {
            const modalTitle = document.getElementById('modal-container')?.querySelector('h2')?.textContent || '';
            if (modalTitle.includes('Lists (Press F1)')) {
                closeModal();
            }
        }
    }
}

// Create a separate overlay for the list modal (when another modal is already open)
function createListModalOverlay(title, content) {
    // Remove any existing list modal
    const existing = document.getElementById('list-modal-overlay');
    if (existing) existing.remove();
    
    // Create new overlay with higher z-index
    const overlay = document.createElement('div');
    overlay.id = 'list-modal-overlay';
    overlay.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-color: rgba(0, 0, 0, 0.5);
        z-index: 10000;
        display: flex;
        justify-content: center;
        align-items: center;
    `;
    
    const modalDiv = document.createElement('div');
    modalDiv.className = 'modal-content list-modal-panel';
    modalDiv.style.cssText = `
        background-color: var(--bg-primary);
        padding: 0;
        border-radius: 8px;
        max-width: 950px;
        width: 90vw;
        max-height: 90vh;
        overflow-y: auto;
        position: relative;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    `;
    
    modalDiv.innerHTML = `
        <div style="padding: 24px;">
            <h2 style="margin-top: 0; margin-bottom: 20px; font-size: 20px; font-weight: 600;">${title}</h2>
            ${content}
        </div>
    `;
    
    overlay.appendChild(modalDiv);
    
    // Close when clicking outside
    overlay.addEventListener('click', (e) => {
        if (e.target === overlay) {
            closeListModal();
        }
    });
    
    document.body.appendChild(overlay);
}

window.onclick = function(event) {
    const modal = document.getElementById('main-modal');
    if (event.target == modal) {
        closeModal();
    }
}

// ==================== UTILITIES ====================

function formatCurrency(amount) {
    return new Intl.NumberFormat('en-PH', {
        style: 'currency',
        currency: 'PHP'
    }).format(amount);
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', { 
        year: 'numeric', 
        month: 'short', 
        day: 'numeric' 
    });
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ==================== EXCEL IMPORT ====================

function setupImportForm() {
    const form = document.getElementById('import-form');
    if (form) {
        form.onsubmit = async (e) => {
            e.preventDefault();
            const fileInput = document.getElementById('excel-file');
            const file = fileInput.files[0];
            
            if (!file) {
                alert('Please select a file');
                return;
            }
            
            const formData = new FormData();
            formData.append('file', file);
            
            const resultDiv = document.getElementById('import-result');
            resultDiv.innerHTML = '<p style="color: var(--accent);">Importing... Please wait.</p>';
            
            try {
                const response = await fetch('/api/import/excel', {
                    method: 'POST',
                    body: formData
                });
                
                const data = await response.json();
                
                if (response.ok) {
                    resultDiv.innerHTML = `
                        <div style="background: rgba(16, 185, 129, 0.15); border: 1px solid var(--success); border-radius: 6px; padding: 16px; color: var(--success);">
                            <strong>${iconHtml('circle-check')} Import successful!</strong>
                            <ul style="margin-top: 12px; padding-left: 20px;">
                                <li>Accounts: ${data.imported.accounts}</li>
                                <li>Payors/Payees: ${data.imported.customers}</li>
                                <li>Suppliers: ${data.imported.suppliers}</li>
                                <li>Transactions: ${data.imported.transactions}</li>
                            </ul>
                        </div>
                    `;
                    fileInput.value = '';
                    
                    // Refresh data
                    setTimeout(() => {
                        loadDashboard();
                        loadAccounts();
                        loadCustomers();
                        loadSuppliers();
                        loadTransactions();
                    }, 1000);
                } else {
                    resultDiv.innerHTML = `
                        <div style="background: rgba(239, 68, 68, 0.15); border: 1px solid var(--danger); border-radius: 6px; padding: 16px; color: var(--danger);">
                            <strong>${iconHtml('triangle-exclamation')} Import failed:</strong> ${data.error}
                        </div>
                    `;
                }
            } catch (error) {
                resultDiv.innerHTML = `
                    <div style="background: rgba(239, 68, 68, 0.15); border: 1px solid var(--danger); border-radius: 6px; padding: 16px; color: var(--danger);">
                        <strong>${iconHtml('triangle-exclamation')} Error:</strong> ${error.message}
                    </div>
                `;
            }
        };
    }
}

function downloadTemplate() {
    window.location.href = '/api/import/template';
}

// Journal Entry Individual Actions
async function viewJournalEntry(entryId, documentType = 'CV') {
    try {
        const response = await fetch(`/api/journal/${entryId}`);
        const entry = await response.json();
        
        // Pass document_type to showJournalModal for editing
        showJournalModal(entry, documentType);
    } catch (error) {
        console.error('Error loading journal entry:', error);
        alert('Error loading journal entry');
    }
}

async function editJournalEntry(entryId) {
    try {
        console.log('Fetching journal entry for editing:', entryId);
        
        // Close the current modal first
        closeModal();
        
        const response = await fetch(`/api/journal/${entryId}`);
        const entry = await response.json();
        
        console.log('Fetched entry data:', entry);
        
        // Small delay to ensure modal is closed
        setTimeout(() => {
            showJournalEditModal(entry);
        }, 100);
    } catch (error) {
        console.error('Error loading journal entry:', error);
        alert('Error loading journal entry');
    }
}

async function printJournalEntry(entryId, documentType = null) {
    // Open window IMMEDIATELY (while user click is still "active") - otherwise pop-up blocker blocks it
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
        alert('Popup was blocked. Please allow popups for this site and try again.\n\nChrome/Edge: Click the popup icon in the address bar → Always allow\nFirefox: Options → Privacy & Security → Permissions → Block pop-up windows → Exceptions');
        return;
    }
    printWindow.document.write('<html><body style="font-family:sans-serif;padding:2em;">Loading voucher...</body></html>');
    try {
        const response = await fetch(`/api/journal/${entryId}`);
        const entry = await response.json();
        
        // Detect document type from reference if not provided
        if (!documentType && entry.reference) {
            const refPrefix = entry.reference.split('-')[0];
            const docTypeMap = {
                'CV': 'CV',
                'OR': 'OR',
                'PO': 'PO',
                'JV': 'JV',
                'SI': 'SI'
            };
            documentType = docTypeMap[refPrefix] || 'CV';
        }
        documentType = documentType || 'CV';
        
        const currentCompanyName = document.querySelector('.company-name')?.textContent?.trim() || 'DELODUR CORPORATION';
        const printContent = createPrintableJournalEntry(entry, documentType, currentCompanyName);
        const docNumber = entry.reference || `${documentType}-${String(entryId).padStart(3, '0')}`;
        printWindow.document.write(`
            <!DOCTYPE html>
            <html>
            <head>
                <title>${docNumber} - ${currentCompanyName}</title>
                <link rel="stylesheet" href="/static/css/style.css">
                <style>
                    .print-header {
                        position: relative;
                        min-height: 130px;
                        margin-bottom: 24px;
                        border-bottom: 2px solid #000;
                        padding-bottom: 12px;
                    }
                    .print-header-left {
                        position: absolute;
                        left: -0.4in;
                        top: 0;
                        width: 250px;
                        padding-left: 0.4in;
                        box-sizing: content-box;
                        text-align: left;
                    }
                    .print-header-center {
                        position: absolute;
                        left: 50%;
                        top: 0;
                        transform: translateX(-50%);
                        text-align: center;
                        width: 50%;
                        min-width: 280px;
                    }
                    .print-header-right {
                        position: absolute;
                        right: 0;
                        bottom: 0;
                        text-align: right;
                        line-height: 1;
                        margin-bottom: 6px;
                    }
                    .print-header .print-company {
                        white-space: nowrap;
                        margin-bottom: 4px;
                    }
                    .print-logo-img {
                        max-height: 118px;
                        max-width: 250px;
                        width: auto;
                        height: auto;
                        object-fit: contain;
                        display: block;
                    }
                    .print-header-cv {
                        font-weight: bold;
                        font-size: 2.2em;
                    }
                    .print-header .print-title {
                        font-size: 24px;
                        font-weight: 700;
                        text-transform: uppercase;
                        white-space: nowrap;
                    }
                    .print-voucher-info {
                        display: flex;
                        justify-content: space-between;
                        align-items: center;
                        margin-bottom: 12px;
                        min-height: 1.5em;
                        line-height: 1.4;
                    }
                    .print-voucher-info > div:last-child {
                        text-align: right;
                        flex-shrink: 0;
                        margin-left: 16px;
                    }
                    .print-particulars {
                        border: 2px solid #000;
                        padding: 12px;
                        margin: 20px 0;
                        min-height: 50px;
                    }
                    .print-particulars strong {
                        display: block;
                        margin-bottom: 8px;
                    }
                    .particulars-content {
                        display: block;
                        padding-left: 0;
                    }
                    .print-signatures {
                        display: flex;
                        justify-content: space-between;
                        margin-top: 36px;
                        padding-top: 8px;
                        gap: 24px;
                    }
                    .print-signature {
                        flex: 1 1 0%;
                        text-align: center;
                        min-width: 0;
                        display: flex;
                        flex-direction: column;
                        align-items: center;
                    }
                    .print-signature-name {
                        font-size: 12px;
                        font-weight: 600;
                        margin-bottom: 0;
                        padding-bottom: 1px;
                        min-height: 0;
                        line-height: 1;
                    }
                    .print-signature-line {
                        border-bottom: 1px solid #000;
                        height: 4px;
                        width: 100%;
                        margin: 0 0 10px 0;
                        max-width: 140px;
                    }
                    .print-signature-label {
                        font-size: 10px;
                        font-weight: 700;
                        text-transform: uppercase;
                        letter-spacing: 0.5px;
                        margin-top: 0;
                    }
                    .print-table {
                        width: 100%;
                        border-collapse: collapse;
                        margin: 20px 0;
                        table-layout: fixed;
                    }
                    .print-table th,
                    .print-table td {
                        border: 1px solid #000;
                        padding: 8px 10px;
                        vertical-align: middle;
                    }
                    .print-table th {
                        background: #f5f5f5;
                        font-weight: 700;
                    }
                    .print-table th.amount {
                        text-align: center;
                    }
                    .print-content {
                        font-size: 14px;
                        line-height: 1.45;
                        padding: 0.4in;
                        max-width: 100%;
                    }
                    .print-balances-row {
                        border-top: 2px solid #000;
                        font-weight: bold;
                    }
                    .print-balances-row td {
                        border-bottom: 3px double #000;
                        font-weight: bold;
                        font-size: 16px;
                    }
                </style>
            </head>
            <body>
                <div class="print-content">
                    ${printContent}
                </div>
            </body>
            </html>
        `);
        printWindow.document.close();
        
        // Wait for content to load then print
        printWindow.onload = function() {
            printWindow.print();
            printWindow.close();
        };
    } catch (error) {
        console.error('Error printing journal entry:', error);
        if (printWindow && !printWindow.closed) printWindow.close();
        alert('Error printing journal entry');
    }
}

function formatDate2307(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    const m = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    const y = d.getFullYear();
    return `${m}   ${day}   ${y}`;
}

function build2307FilledHtml(data) {
    const payee = data.payee || {};
    const payor = data.payor || {};
    const rows = data.rows || [];
    const periodFrom = formatDate2307(data.period_from);
    const periodTo = formatDate2307(data.period_to);
    const formatNum = (n) => (n == null || n === '') ? '' : Number(n).toLocaleString('en-PH', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

    const birCss = `
        .bir-2307-wrap { font-family: Arial, Helvetica, sans-serif; font-size: 10px; color: #000; max-width: 8.5in; margin: 0 auto; }
        .bir-2307-wrap * { box-sizing: border-box; }
        .bir-2307-wrap table { border-collapse: collapse; width: 100%; }
        .bir-2307-wrap td, .bir-2307-wrap th { border: 1px solid #000; padding: 5px 6px; vertical-align: top; }
        .bir-2307-wrap .b { font-weight: bold; }
        .bir-2307-wrap .c { text-align: center; }
        .bir-2307-wrap .r { text-align: right; }
        .bir-2307-wrap .cell-empty { min-height: 20px; background: #fff; }
        .bir-2307-wrap .cell-grey { background: #e0e0e0; font-weight: bold; }
        .bir-2307-wrap .cell-grey-nobold { background: #e8e8e8; }
        .bir-2307-wrap .tin-cell { width: 18px; text-align: center; font-family: monospace; }
        .bir-2307-wrap .date-cell { width: 22px; text-align: center; }
        .bir-2307-wrap .sig-line { border-bottom: 1px solid #000; min-height: 22px; }
        .bir-2307-wrap .footnote { font-size: 8px; margin-top: 8px; padding: 0; border: none; }
    `;

    const periodRow = (fromVal, toVal) => `
        <tr>
            <td style="width:1%;white-space:nowrap;" class="b">1</td>
            <td style="width:12%;">For the Period</td>
            <td style="width:3%;">From</td>
            <td colspan="8" style="padding:2px;">${fromVal ? `<span style="border:1px solid #000;padding:2px 4px;display:inline-block;">${escapeHtml(fromVal)}</span>` : '<span style="display:inline-block;border:1px solid #000;min-width:70px;min-height:18px;"></span>'} <span style="font-size:9px;">(MM/DD/YYYY)</span></td>
            <td style="width:2%;">To</td>
            <td colspan="8" style="padding:2px;">${toVal ? `<span style="border:1px solid #000;padding:2px 4px;display:inline-block;">${escapeHtml(toVal)}</span>` : '<span style="display:inline-block;border:1px solid #000;min-width:70px;min-height:18px;"></span>'} <span style="font-size:9px;">(MM/DD/YYYY)</span></td>
        </tr>`;

    let part3Body = '';
    part3Body += rows.map(r => `<tr><td>${escapeHtml(r.income_payment_type || '')}</td><td class="c">${escapeHtml(r.atc || '')}</td><td class="r">${formatNum(r.month1)}</td><td class="r">${formatNum(r.month2)}</td><td class="r">${formatNum(r.month3)}</td><td class="r">${formatNum(r.total)}</td><td class="r">${formatNum(r.tax_withheld)}</td></tr>`).join('');
    if (rows.length) {
        const m1 = rows.reduce((s, r) => s + (Number(r.month1) || 0), 0);
        const m2 = rows.reduce((s, r) => s + (Number(r.month2) || 0), 0);
        const m3 = rows.reduce((s, r) => s + (Number(r.month3) || 0), 0);
        const tot = rows.reduce((s, r) => s + (Number(r.total) || 0), 0);
        const tax = rows.reduce((s, r) => s + (Number(r.tax_withheld) || 0), 0);
        part3Body += `<tr class="cell-grey"><td class="b">Total</td><td></td><td class="r">${formatNum(m1)}</td><td class="r">${formatNum(m2)}</td><td class="r">${formatNum(m3)}</td><td class="r">${formatNum(tot)}</td><td class="r">${formatNum(tax)}</td></tr>`;
    }
    part3Body += `<tr class="cell-grey"><td class="b">Money Payments Subject to Withholding of Business Tax (Government &amp; Private)</td><td></td><td></td><td></td><td></td><td></td><td></td></tr>`;
    for (let i = 0; i < 5; i++) part3Body += '<tr><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr>';
    part3Body += '<tr class="cell-grey"><td class="b">Total</td><td></td><td></td><td></td><td></td><td></td><td></td></tr>';

    const bodyContent = `
<div class="bir-2307-wrap">
<table style="margin-bottom:0;">
    <tr>
        <td style="width:14%;border:1px solid #000;padding:6px;vertical-align:top;"><span class="b">For BIR Use Only</span><br/>BCS/ Item:</td>
        <td style="width:52%;border:1px solid #000;padding:8px;" class="c">
            <div style="font-weight:bold;">Republic of the Philippines</div>
            <div style="font-weight:bold;">Department of Finance</div>
            <div style="font-weight:bold;">Bureau of Internal Revenue</div>
        </td>
        <td style="width:34%;border:1px solid #000;padding:6px;" class="r"><span style="font-size:9px;">2307 01/18ENCS</span></td>
    </tr>
</table>
<table style="margin-bottom:0;margin-top:-1px;">
    <tr>
        <td style="width:22%;border:1px solid #000;padding:8px;vertical-align:middle;">
            <span class="b">BIR Form No.</span><br/><span style="font-size:18px;font-weight:bold;">2307</span><br/><span style="font-size:9px;">January 2018 (ENCS)</span>
        </td>
        <td style="width:78%;border:1px solid #000;padding:10px;" class="c">
            <span style="font-size:14px;font-weight:bold;">Certificate of Creditable Tax Withheld at Source</span>
        </td>
    </tr>
</table>
<table style="margin-bottom:8px;margin-top:-1px;">
    <tr><td style="border:1px solid #000;border-top:2px solid #000;padding:6px;">Fill in all applicable spaces. Mark all appropriate boxes with an &quot;X&quot;.</td></tr>
</table>

<table style="margin-top:4px;">
    <tr><td colspan="3" class="cell-grey c b" style="padding:8px;border:2px solid #000;">Part I – Payee Information</td></tr>
    ${periodRow(periodFrom, periodTo)}
    <tr><td style="width:1%;" class="b">2</td><td style="width:28%;">Taxpayer Identification Number (TIN)</td><td colspan="12" style="border:1px solid #000;padding:4px 6px;font-family:monospace;">${escapeHtml(payee.tin || '')}</td></tr>
    <tr><td style="width:1%;" class="b">3</td><td style="width:20%;">Payee's Name (Last Name, First Name, Middle Name for Individual OR Registered Name for Non-Individual)</td><td style="border:1px solid #000;min-height:22px;">${escapeHtml(payee.name || '')}</td></tr>
    <tr><td class="b">4</td><td>Registered Address</td><td style="border:1px solid #000;">${escapeHtml(payee.address || '')}</td><td style="width:8%;">4A ZIP Code</td><td colspan="4" style="border:1px solid #000;padding:2px;">&nbsp;</td></tr>
    <tr><td class="b">5</td><td>Foreign Address, if applicable</td><td colspan="6" style="border:1px solid #000;min-height:22px;"></td></tr>
</table>

<table style="margin-top:4px;">
    <tr><td colspan="3" class="cell-grey c b" style="padding:8px;border:2px solid #000;">Part II – Payor Information</td></tr>
    <tr><td style="width:1%;" class="b">6</td><td style="width:28%;">Taxpayer Identification Number (TIN)</td><td colspan="12" style="padding:2px;border:1px solid #000;">${escapeHtml(payor.tin || '')}</td></tr>
    <tr><td class="b">7</td><td>Payor's Name (Last Name, First Name, Middle Name for Individual OR Registered Name for Non-Individual)</td><td style="border:1px solid #000;">${escapeHtml(payor.name || '')}</td></tr>
    <tr><td class="b">8</td><td>Registered Address</td><td style="border:1px solid #000;">${escapeHtml(payor.address || '')}</td><td style="width:8%;">8A ZIP Code</td><td colspan="4" style="border:1px solid #000;"></td></tr>
</table>

<table style="margin-top:4px;">
    <tr><td colspan="7" class="cell-grey c b" style="padding:8px;border:2px solid #000;">Part III – Details of Monthly Income Payments and Taxes Withheld</td></tr>
    <tr class="cell-grey">
        <th style="width:28%;border:1px solid #000;padding:6px;">Income Payments Subject to Expanded Withholding Tax</th>
        <th style="width:10%;border:1px solid #000;" class="c">ATC</th>
        <th colspan="4" class="c" style="border:1px solid #000;">AMOUNT OF INCOME PAYMENTS</th>
        <th style="width:14%;border:1px solid #000;" class="c">Tax Withheld for the Quarter</th>
    </tr>
    <tr class="cell-grey">
        <td style="border:1px solid #000;"></td>
        <td style="border:1px solid #000;"></td>
        <td class="c" style="border:1px solid #000;font-size:9px;">1st Month of the Quarter</td>
        <td class="c" style="border:1px solid #000;font-size:9px;">2nd Month of the Quarter</td>
        <td class="c" style="border:1px solid #000;font-size:9px;">3rd Month of the Quarter</td>
        <td class="c" style="border:1px solid #000;font-size:9px;">Total</td>
        <td style="border:1px solid #000;"></td>
    </tr>
    ${part3Body}
</table>

<table style="margin-top:6px;">
    <tr><td class="cell-grey-nobold" style="padding:10px;border:1px solid #000;font-size:9px;">We declare under the penalties of perjury that this certificate has been made in good faith, verified by us, and to the best of our knowledge and belief, is true and correct, pursuant to the provisions of the National Internal Revenue Code, as amended, and the regulations issued under authority thereof. Further, we give our consent to the processing of our information as contemplated under the Data Privacy Act of 2012 (R.A. No. 10173) for legitimate and lawful purposes.</td></tr>
</table>

<table style="margin-top:10px;">
    <tr><td style="border:none;padding:4px 0;" class="c">Signature over Printed Name of Payor/Payor's Authorized Representative/Tax Agent</td></tr>
    <tr><td class="sig-line" style="border:1px solid #000;"></td></tr>
    <tr><td style="border:none;padding:2px 0;font-size:9px;" class="c">(Indicate Title/Designation and TIN)</td></tr>
    <tr>
        <td style="border:none;padding:6px 0;">
            <table style="border:none;"><tr>
                <td style="border:none;width:45%;">Tax Agent Accreditation No./<br/>Attorney's Roll No. (if applicable)<br/><span class="sig-line" style="display:block;margin-top:4px;"></span></td>
                <td style="border:none;width:25%;" class="c">Date of Issue<br/><span style="font-size:8px;">(MM/DD/YYYY)</span><br/><span class="sig-line" style="display:block;margin-top:2px;"></span></td>
                <td style="border:none;width:25%;" class="c">Date of Expiry<br/><span style="font-size:8px;">(MM/DD/YYYY)</span><br/><span class="sig-line" style="display:block;margin-top:2px;"></span></td>
            </tr></table>
        </td>
    </tr>
    <tr><td style="border:none;padding:12px 0;" class="c b">CONFORME:</td></tr>
    <tr><td style="border:none;padding:4px 0;" class="c">Signature over Printed Name of Payee/Payee's Authorized Representative/Tax Agent</td></tr>
    <tr><td class="sig-line" style="border:1px solid #000;"></td></tr>
    <tr><td style="border:none;padding:2px 0;font-size:9px;" class="c">(Indicate Title/Designation and TIN)</td></tr>
    <tr>
        <td style="border:none;padding:6px 0;">
            <table style="border:none;"><tr>
                <td style="border:none;width:45%;">Tax Agent Accreditation No./<br/>Attorney's Roll No. (If applicable)<br/><span class="sig-line" style="display:block;margin-top:4px;"></span></td>
                <td style="border:none;width:25%;" class="c">Date of Issue<br/><span style="font-size:8px;">(MM/DD/YYYY)</span><br/><span class="sig-line" style="display:block;margin-top:2px;"></span></td>
                <td style="border:none;width:25%;" class="c">Date of Expiry<br/><span style="font-size:8px;">(MM/DD/YYYY)</span><br/><span class="sig-line" style="display:block;margin-top:2px;"></span></td>
            </tr></table>
        </td>
    </tr>
</table>

<p class="footnote" style="border:none;">*NOTE: The BIR Data Privacy is in the BIR website (www.bir.gov.ph)</p>
</div>`;

    return { birCss, bodyContent };
}

async function print2307Form(entryId, documentType) {
    try {
        const response = await fetch(`/api/journal/${entryId}/2307`);
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.error || 'Failed to load 2307 data');
        }
        const data = await response.json();
        const filledPdfUrl = `/api/forms/2307/filled/${entryId}`;
        const pdfOk = await fetch(filledPdfUrl, { method: 'HEAD' }).then(r => r.ok && (r.headers.get('content-type') || '').toLowerCase().includes('pdf'));
        const { birCss, bodyContent } = build2307FilledHtml(data);

        let modalContent;
        let buttons;
        if (pdfOk) {
            modalContent = `
                <style>.bir-2307-box { margin: 0; }
                .bir-2307-iframe { width: 100%; height: 72vh; min-height: 520px; border: 1px solid var(--border-color); border-radius: 6px; background: #fff; display: block; }</style>
                <div class="bir-2307-box"><iframe src="${filledPdfUrl}" class="bir-2307-iframe" title="BIR Form 2307"></iframe></div>`;
            buttons = [
                { text: 'Open in new tab', class: 'btn-secondary', onclick: () => window.open(filledPdfUrl, '_blank', 'noopener') },
                { text: 'Print', class: 'btn-primary', onclick: () => { const w = window.open(filledPdfUrl, '_blank', 'noopener'); if (w) w.onload = () => { try { w.print(); } catch (e) { w.close(); } }; } },
                { text: 'Calibration PDF', class: 'btn-secondary', onclick: () => window.open('/api/forms/2307/calibration', '_blank', 'noopener'), title: 'Open calibration overlay to tune field alignment' },
                { text: 'Close', onclick: closeModal }
            ];
        } else {
            modalContent = `
                <style>.bir-2307-wrap { font-family: Arial, sans-serif; font-size: 11px; color: #000; }
                .bir-2307-print-area { max-height: 70vh; overflow: auto; padding: 12px; border: 1px solid var(--border-color); border-radius: 6px; background: #fff; }
                ${birCss}</style>
                <p style="margin-bottom:8px;font-size:12px;">Filled BIR Form 2307 (use Print to print this form)</p>
                <div class="bir-2307-wrap bir-2307-print-area">${bodyContent}</div>`;
            const doPrint = () => {
                const printWin = window.open('', '_blank');
                const built = build2307FilledHtml(data);
                const printCss = built.birCss.replace(/\\.bir-2307-wrap /g, '');
                printWin.document.write('<!DOCTYPE html><html><head><meta charset="UTF-8"><title>BIR Form 2307 - ' + (data.reference || '') + '</title><style>body{font-family:Arial,sans-serif;font-size:11px;margin:0;padding:12px 16px;} ' + printCss + ' @media print{body{padding:0;}}</style></head><body>' + built.bodyContent + '</body></html>');
                printWin.document.close();
                printWin.onload = () => { printWin.print(); printWin.close(); };
            };
            buttons = [
                { text: 'Print', class: 'btn-primary', onclick: doPrint },
                { text: 'Calibration PDF', class: 'btn-secondary', onclick: () => window.open('/api/forms/2307/calibration', '_blank', 'noopener'), title: 'Open calibration overlay to tune field alignment' },
                { text: 'Close', onclick: closeModal }
            ];
        }
        createModal('BIR Form 2307 — ' + (data.reference || ''), modalContent, buttons);
    } catch (error) {
        console.error('Error loading 2307:', error);
        alert('Error loading 2307: ' + (error.message || 'Unknown error'));
    }
}

function showJournalViewModal(entry) {
    const cvNumber = `CV-${String(entry.id).padStart(3, '0')}`;
    const entryDate = new Date(entry.date).toLocaleDateString();
    
    let postingsHtml = '';
    let totalDebit = 0;
    let totalCredit = 0;
    
    entry.postings.forEach(posting => {
        const debitAmount = posting.type === 'debit' ? posting.amount : 0;
        const creditAmount = posting.type === 'credit' ? posting.amount : 0;
        totalDebit += debitAmount;
        totalCredit += creditAmount;
        
        const subsidiaryDisplay = (posting.subsidiary && String(posting.subsidiary).trim().toUpperCase() !== 'N/A') ? posting.subsidiary : '';
        postingsHtml += `
            <tr>
                <td>${posting.account_code || ''}</td>
                <td>${subsidiaryDisplay}</td>
                <td>${posting.account_name}</td>
                <td class="amount">${debitAmount > 0 ? formatCurrency(debitAmount) : ''}</td>
                <td class="amount">${creditAmount > 0 ? formatCurrency(creditAmount) : ''}</td>
            </tr>
        `;
    });
    
    const currentCompanyName = document.querySelector('.company-name')?.textContent?.trim() || 'DELODUR CORPORATION';
    const modalContent = `
        <div class="journal-view-container">
            <!-- Header Section -->
            <div class="view-header">
                <div class="company-info">
                    <h2>${currentCompanyName}</h2>
                    <h3>DISBURSEMENT VOUCHER</h3>
                </div>
                <div class="cv-info">
                    <div class="cv-number-display">
                        <label>CV NUMBER:</label>
                        <span>${cvNumber}</span>
                    </div>
                    <div class="date-display">
                        <label>DATE:</label>
                        <span>${entryDate}</span>
                    </div>
                </div>
            </div>
            
            <!-- Voucher Details -->
            <div class="voucher-details">
                <div class="detail-row">
                    <div class="detail-item">
                        <label>PAYABLE NAME:</label>
                        <span>${entry.payable_name || ''}</span>
                    </div>
                    <div class="detail-item">
                        <label>FIGURES:</label>
                        <span>${entry.figures != null && entry.figures !== '' ? formatCurrency(parseFloat(entry.figures)) : formatCurrency(totalDebit)}</span>
                    </div>
                </div>
                <div class="detail-row">
                    <div class="detail-item">
                        <label>AMOUNT IN WORDS:</label>
                        <span>${entry.amount_in_words ? entry.amount_in_words.toUpperCase() : numberToWords(totalDebit).toUpperCase()}</span>
                    </div>
                    <div class="detail-item">
                        <label>CHECK NUMBER:</label>
                        <span>${entry.check_number || ''}</span>
                    </div>
                </div>
                <div class="detail-row full-width">
                    <div class="detail-item">
                        <label>PARTICULARS:</label>
                        <span>${entry.description}</span>
                    </div>
                </div>
            </div>
            
            <!-- Accounting Table -->
            <div class="accounting-section">
                <table class="view-table">
                    <thead>
                        <tr>
                            <th>CODE</th>
                            <th>SUBSIDIARY</th>
                            <th>ACCOUNT TITLE</th>
                            <th>DEBIT</th>
                            <th>CREDIT</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${postingsHtml}
                        <tr class="totals-row">
                            <td colspan="3"><strong>BALANCES:</strong></td>
                            <td class="amount"><strong>${formatCurrency(totalDebit)}</strong></td>
                            <td class="amount"><strong>${formatCurrency(totalCredit)}</strong></td>
                        </tr>
                    </tbody>
                </table>
            </div>
            
            <!-- Action Buttons -->
            <div class="modal-actions">
                <button class="btn btn-primary" onclick="editJournalEntry(${entry.id});">Edit Entry</button>
                <button class="btn btn-success" onclick="closeModal(); printJournalEntry(${entry.id});">Print Voucher</button>
                <button class="btn btn-secondary" onclick="closeModal();">Close</button>
            </div>
        </div>
    `;
    
    createModal('', modalContent, []);
}

function showJournalEditModal(entry) {
    // This will reuse the existing journal modal but populate it with the entry data
    showJournalModal(entry);
}

function createPrintableJournalEntry(entry, documentType = 'CV', companyName = null) {
    const currentCompany = companyName || document.querySelector('.company-name')?.textContent?.trim() || 'DELODUR CORPORATION';
    const docNumber = entry.reference || `${documentType}-${String(entry.id).padStart(3, '0')}`;
    const entryDate = new Date(entry.date).toLocaleDateString();
    
    const docTypeMap = {
        'CV': { title: 'DISBURSEMENT VOUCHER', numberLabel: 'CV NUMBER' },
        'OR': { title: 'OFFICIAL RECEIPT', numberLabel: 'OR NUMBER' },
        'PO': { title: 'PURCHASE ORDER', numberLabel: 'PO NUMBER' },
        'JV': { title: 'JOURNAL VOUCHER', numberLabel: 'JV NUMBER' },
        'SI': { title: 'SALES INVOICE', numberLabel: 'SI NUMBER' }
    };
    
    const docInfo = docTypeMap[documentType] || docTypeMap['CV'];
    
    let postingsHtml = '';
    let totalDebit = 0;
    let totalCredit = 0;
    
    entry.postings.forEach(posting => {
        const debitAmount = posting.type === 'debit' ? posting.amount : 0;
        const creditAmount = posting.type === 'credit' ? posting.amount : 0;
        totalDebit += debitAmount;
        totalCredit += creditAmount;
        const subsidiaryDisplay = (posting.subsidiary && String(posting.subsidiary).trim().toUpperCase() !== 'N/A') ? posting.subsidiary : '';
        postingsHtml += `
            <tr>
                <td>${posting.account_code || ''}</td>
                <td>${subsidiaryDisplay}</td>
                <td>${posting.account_name}</td>
                <td class="amount">${debitAmount > 0 ? formatCurrency(debitAmount) : ''}</td>
                <td class="amount">${creditAmount > 0 ? formatCurrency(creditAmount) : ''}</td>
            </tr>
        `;
    });
    
    // Always show 10 rows - add empty rows if needed
    const numPostings = entry.postings.length;
    const numEmptyRows = 10 - numPostings;
    
    for (let i = 0; i < numEmptyRows; i++) {
        postingsHtml += `
            <tr>
                <td>&nbsp;</td>
                <td>&nbsp;</td>
                <td>&nbsp;</td>
                <td class="amount">&nbsp;</td>
                <td class="amount">&nbsp;</td>
            </tr>
        `;
    }
    
    const isGermanMotors = (currentCompany || '').toUpperCase().includes('GERMAN MOTORS');
    const headerLeftHtml = isGermanMotors
        ? '<div class="print-header-left"><img src="/static/german-logo.png" alt="" class="print-logo-img"></div>'
        : '';
    return `
        <div class="print-header">
            ${headerLeftHtml}
            <div class="print-header-center">
                <div class="print-company">${currentCompany}</div>
                <div class="print-title">${docInfo.title}</div>
            </div>
            <div class="print-header-right"><div class="print-header-cv">${docNumber}</div></div>
        </div>
        
        <div class="print-voucher-info">
            <div><strong>PAYABLE NAME:</strong> ${entry.payable_name || ''}</div>
            <div><strong>DATE:</strong> ${entryDate}</div>
        </div>
        
        <div class="print-voucher-info">
            <div><strong>AMOUNT IN WORDS:</strong> ${entry.amount_in_words ? entry.amount_in_words.toUpperCase() : numberToWords(totalDebit).toUpperCase()}</div>
            <div><strong>FIGURES:</strong> ${entry.figures != null && entry.figures !== '' ? formatCurrency(parseFloat(entry.figures)) : formatCurrency(totalDebit)}</div>
        </div>
        
        <div class="print-voucher-info">
            <div><strong>CHECK NUMBER:</strong> ${entry.check_number || ''}</div>
            <div>&nbsp;</div>
        </div>
        
        <div class="print-particulars">
            <strong>PARTICULARS:</strong> <span class="particulars-content">${entry.description}</span>
        </div>
        
        <table class="print-table">
            <thead>
                <tr>
                    <th>CODE</th>
                    <th>SUBSIDIARY</th>
                    <th>ACCOUNT TITLE</th>
                    <th class="amount">DEBIT</th>
                    <th class="amount">CREDIT</th>
                </tr>
            </thead>
            <tbody>
                ${postingsHtml}
                <tr class="print-balances-row">
                    <td colspan="3">BALANCES</td>
                    <td class="amount">${formatCurrency(totalDebit)}</td>
                    <td class="amount">${formatCurrency(totalCredit)}</td>
                </tr>
            </tbody>
        </table>
        
        <div class="print-signatures">
            <div class="print-signature">
                <div class="print-signature-name">&nbsp;</div>
                <div class="print-signature-line"></div>
                <div class="print-signature-label">PREPARED BY</div>
            </div>
            <div class="print-signature">
                <div class="print-signature-name">RCV</div>
                <div class="print-signature-line"></div>
                <div class="print-signature-label">REVIEWED BY</div>
            </div>
            <div class="print-signature">
                <div class="print-signature-name">${getApprovedByForCompany(currentCompany)}</div>
                <div class="print-signature-line"></div>
                <div class="print-signature-label">APPROVED BY</div>
            </div>
            <div class="print-signature">
                <div class="print-signature-name">&nbsp;</div>
                <div class="print-signature-line"></div>
                <div class="print-signature-label">RECEIVED BY</div>
            </div>
        </div>
    `;
}

// APPROVED BY per company: GERMAN MOTORS = ASH, DELODUR CORPORATION = ATB, AMV = ATB/RGN
function getApprovedByForCompany(companyName) {
    if (!companyName || typeof companyName !== 'string') return '';
    const name = companyName.toUpperCase();
    if (name.includes('GERMAN MOTORS')) return 'ASH';
    if (name.includes('DELODUR')) return 'ATB';
    if (name.includes('AMV')) return 'ATB/RGN';
    return '';
}

// ==================== ABOUT ====================

async function loadAbout() {
    const el = document.getElementById('about-documentation');
    if (!el) return;
    el.textContent = 'Loading documentation…';
    try {
        const res = await fetch('/api/about/documentation');
        const data = await res.json().catch(() => ({}));
        el.textContent = data.content || 'Documentation unavailable.';
    } catch (e) {
        el.textContent = 'Failed to load documentation.';
    }
}

// ==================== BIR 2307 ALIGNMENT ====================

let _align2307Coords = null;

async function loadAlign2307Page() {
    const formEl = document.getElementById('align-2307-form');
    const previewBtn = document.getElementById('align-2307-preview');
    const saveBtn = document.getElementById('align-2307-save');
    if (!formEl || !previewBtn || !saveBtn) return;

    try {
        const res = await fetch('/api/forms/2307/coords');
        if (!res.ok) throw new Error('Failed to load coords');
        const coords = await res.json();
        _align2307Coords = coords;

        const fields = [];
        for (const [key, val] of Object.entries(coords)) {
            if (key.startsWith('_')) continue;
            if (Array.isArray(val) && val.length >= 2) {
                fields.push({ key, type: 'xy', x: val[0], y: val[1] });
            } else if (typeof val === 'number') {
                fields.push({ key, type: 'num', value: val });
            }
        }

        formEl.innerHTML = fields.map(f => {
            if (f.type === 'xy') {
                return `
                    <div style="margin-bottom:12px; display:grid; grid-template-columns: 1fr auto auto; gap:6px; align-items:center;">
                        <label style="font-size:12px; font-weight:600;">${f.key}</label>
                        <input type="number" step="1" data-key="${f.key}" data-xy="x" value="${Math.round(f.x)}" style="width:60px; padding:6px 8px; font-size:12px; border-radius:4px; border:1px solid var(--border-color);">
                        <input type="number" step="1" data-key="${f.key}" data-xy="y" value="${Math.round(f.y)}" style="width:60px; padding:6px 8px; font-size:12px; border-radius:4px; border:1px solid var(--border-color);">
                    </div>`;
            }
            return `
                <div style="margin-bottom:12px;">
                    <label style="font-size:12px; font-weight:600;">${f.key}</label>
                    <input type="number" step="0.1" data-key="${f.key}" data-scalar value="${f.value}" style="width:80px; padding:6px 8px; font-size:12px; margin-left:8px; border-radius:4px; border:1px solid var(--border-color);">
                </div>`;
        }).join('');

        previewBtn.onclick = align2307Preview;
        saveBtn.onclick = align2307Save;

        formEl.querySelectorAll('input').forEach(inp => {
            inp.addEventListener('input', () => {
                clearTimeout(window._align2307PreviewTimer);
                window._align2307PreviewTimer = setTimeout(align2307Preview, 400);
            });
        });

        align2307Preview();
    } catch (e) {
        console.error('Align 2307 load error:', e);
        formEl.innerHTML = '<p style="color:var(--danger);">Failed to load coordinates.</p>';
    }
}

function align2307CollectCoords() {
    const coords = {};
    document.querySelectorAll('#align-2307-form input[data-key]').forEach(inp => {
        const key = inp.dataset.key;
        if (inp.dataset.xy === 'x') {
            if (!coords[key]) coords[key] = [0, 0];
            coords[key][0] = parseFloat(inp.value) || 0;
        } else if (inp.dataset.xy === 'y') {
            if (!coords[key]) coords[key] = [0, 0];
            coords[key][1] = parseFloat(inp.value) || 0;
        } else if (inp.dataset.scalar !== undefined) {
            coords[key] = parseFloat(inp.value);
        }
    });
    return coords;
}

async function align2307Preview() {
    const frame = document.getElementById('align-2307-preview-frame');
    if (!frame) return;
    const coords = align2307CollectCoords();
    try {
        const res = await fetch('/api/forms/2307/calibration', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ coords })
        });
        if (!res.ok) throw new Error('Preview failed');
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        frame.src = url;
    } catch (e) {
        console.error('Preview error:', e);
        frame.srcdoc = '<p style="padding:20px; color:red;">Preview failed. ' + (e.message || '') + '</p>';
    }
}

async function align2307Save() {
    const coords = align2307CollectCoords();
    try {
        const res = await fetch('/api/forms/2307/coords', {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(coords)
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({}));
            throw new Error(err.error || 'Save failed');
        }
        alert('Saved. Filled 2307 PDFs will use these coordinates.');
        align2307Preview();
    } catch (e) {
        alert('Save failed: ' + (e.message || e));
    }
}

// ==================== USER MANAGEMENT ====================

async function loadUsers() {
    try {
        const response = await fetch('/api/users');
        if (!response.ok) {
            if (response.status === 403) {
                alert('Access denied. Manager role required.');
                return;
            }
            throw new Error('Failed to load users');
        }
        
        const users = await response.json();
        const container = document.getElementById('users-list');
        container.innerHTML = '';
        
        if (users.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: var(--text-secondary); padding: 40px;">No users found.</p>';
            return;
        }
        
        // Create table
        const table = document.createElement('table');
        table.className = 'users-table';
        table.innerHTML = `
            <thead>
                <tr>
                    <th>USERNAME</th>
                    <th>FULL NAME</th>
                    <th>ROLE</th>
                    <th>EMAIL</th>
                    <th>STATUS</th>
                    <th>LAST LOGIN</th>
                    <th>ACTIONS</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;
        
        const tbody = table.querySelector('tbody');
        users.forEach(user => {
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><strong>${escapeHtml(user.username)}</strong></td>
                <td>${escapeHtml(user.full_name)}</td>
                <td>
                    <span class="role-badge role-${user.role.toLowerCase()}" style="padding: 4px 10px; background: ${user.role === 'MANAGER' ? '#3b82f6' : '#10b981'}; color: white; border-radius: 4px; font-size: 11px; font-weight: 600; text-transform: uppercase;">
                        ${user.role}
                    </span>
                </td>
                <td>${escapeHtml(user.email || '-')}</td>
                <td>
                    <span style="color: ${user.is_active ? '#059669' : '#dc2626'}; font-weight: 600; font-size: 13px;">
                        ${user.is_active ? '● Active' : '● Inactive'}
                    </span>
                </td>
                <td style="color: var(--text-secondary); font-size: 13px;">${user.last_login ? formatDate(user.last_login) : 'Never'}</td>
                <td>
                    <button class="btn btn-sm btn-secondary" onclick="editUser(${user.id})" style="margin-right: 4px;">Edit</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteUser(${user.id})">Delete</button>
                </td>
            `;
            tbody.appendChild(row);
        });
        
        container.appendChild(table);
    } catch (error) {
        console.error('Error loading users:', error);
        document.getElementById('users-list').innerHTML = '<p style="color: var(--danger);">Error loading users</p>';
    }
}

function showUserModal(existingUser = null) {
    const isEditing = existingUser !== null;
    const modalContent = `
        <form id="form-user">
            <div class="form-group">
                <label for="user-username">Username:</label>
                <input type="text" id="user-username" required value="${existingUser?.username || ''}" ${isEditing ? '' : 'autocomplete="off"'}">
            </div>
            <div class="form-group">
                <label for="user-fullname">Full Name:</label>
                <input type="text" id="user-fullname" required value="${existingUser?.full_name || ''}">
            </div>
            <div class="form-group">
                <label for="user-email">Email:</label>
                <input type="email" id="user-email" value="${existingUser?.email || ''}">
            </div>
            <div class="form-group">
                <label for="user-role">Role:</label>
                <select id="user-role" required>
                    <option value="ACCOUNTING" ${existingUser?.role === 'ACCOUNTING' ? 'selected' : ''}>ACCOUNTING</option>
                    <option value="MANAGER" ${existingUser?.role === 'MANAGER' ? 'selected' : ''}>MANAGER</option>
                </select>
            </div>
            <div class="form-group">
                <label for="user-password">${isEditing ? 'New Password (leave blank to keep current):' : 'Password:'}</label>
                <input type="password" id="user-password" ${isEditing ? '' : 'required'} autocomplete="new-password">
            </div>
            <div class="form-group">
                <label for="user-active" style="display: flex; align-items: center; gap: 8px;">
                    <input type="checkbox" id="user-active" ${existingUser?.is_active !== false ? 'checked' : ''} style="width: auto;">
                    <span>Active</span>
                </label>
            </div>
            <div class="form-actions" style="margin-top: 20px; display: flex; gap: 10px; justify-content: flex-end;">
                <button type="button" class="btn btn-primary" onclick="saveUser(${existingUser?.id || 'null'})">${isEditing ? 'Update' : 'Create'}</button>
                <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
            </div>
        </form>
    `;
    
    createModal(isEditing ? 'Edit User' : 'Add User', modalContent);
}

async function saveUser(userId) {
    const username = document.getElementById('user-username').value;
    const fullName = document.getElementById('user-fullname').value;
    const email = document.getElementById('user-email').value;
    const role = document.getElementById('user-role').value;
    const password = document.getElementById('user-password').value;
    const isActive = document.getElementById('user-active').checked;
    
    if (!username || !fullName || !role) {
        alert('Please fill in all required fields');
        return;
    }
    
    const isEditing = userId !== null;
    if (!isEditing && !password) {
        alert('Password is required for new users');
        return;
    }
    
    const data = {
        username,
        full_name: fullName,
        email,
        role,
        is_active: isActive
    };
    
    if (password) {
        data.password = password;
    }
    
    try {
        const url = isEditing ? `/api/users/${userId}` : '/api/users';
        const method = isEditing ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        
        if (response.ok) {
            closeModal();
            loadUsers();
            alert(isEditing ? 'User updated successfully' : 'User created successfully');
        } else {
            const error = await response.json();
            alert('Error: ' + (error.error || 'Failed to save user'));
        }
    } catch (error) {
        console.error('Error saving user:', error);
        alert('Error saving user');
    }
}

function editUser(userId) {
    fetch(`/api/users`)
        .then(response => response.json())
        .then(users => {
            const user = users.find(u => u.id === userId);
            if (user) {
                showUserModal(user);
            } else {
                alert('User not found');
            }
        })
        .catch(error => {
            console.error('Error loading user:', error);
            alert('Error loading user');
        });
}

async function deleteUser(userId) {
    if (!confirm('Are you sure you want to delete this user? This action cannot be undone.')) {
        return;
    }
    
    try {
        const response = await fetch(`/api/users/${userId}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadUsers();
            alert('User deleted successfully');
        } else {
            const error = await response.json();
            alert('Error: ' + (error.error || 'Failed to delete user'));
        }
    } catch (error) {
        console.error('Error deleting user:', error);
        alert('Error deleting user');
    }
}

// ==================== SETTINGS ====================

function showSettingsModal() {
    // Get current theme from localStorage
    const currentTheme = localStorage.getItem('theme') || 'light';
    
    const modalContent = `
        <div class="settings-content">
            <div class="settings-section">
                <h3 class="settings-section-title">Appearance</h3>
                <div class="theme-selector">
                    <div class="theme-option ${currentTheme === 'light' ? 'active' : ''}" onclick="setTheme('light')">
                        <div class="theme-preview light-preview">
                            <div style="background: var(--bg-primary); height: 40px; border-radius: 4px 4px 0 0; border: 1px solid var(--border-color);"></div>
                            <div style="background: var(--bg-secondary); height: 20px; border: 1px solid var(--border-color); border-top: none;"></div>
                        </div>
                        <div class="theme-label">
                            <strong>Light Mode</strong>
                            <span class="theme-desc">Clean and bright interface</span>
                        </div>
                        ${currentTheme === 'light' ? '<div class="theme-check"><i class="fa-solid fa-check"></i></div>' : ''}
                    </div>
                    <div class="theme-option ${currentTheme === 'dark' ? 'active' : ''}" onclick="setTheme('dark')">
                        <div class="theme-preview dark-preview">
                            <div style="background: #1f2937; height: 40px; border-radius: 4px 4px 0 0; border: 1px solid #374151;"></div>
                            <div style="background: #111827; height: 20px; border: 1px solid #374151; border-top: none;"></div>
                        </div>
                        <div class="theme-label">
                            <strong>Dark Mode</strong>
                            <span class="theme-desc">Easy on the eyes</span>
                        </div>
                        ${currentTheme === 'dark' ? '<div class="theme-check"><i class="fa-solid fa-check"></i></div>' : ''}
                    </div>
                </div>
            </div>
        </div>
    `;
    
    createModal('Settings', modalContent);
}

function setTheme(theme) {
    // Save theme preference
    localStorage.setItem('theme', theme);
    
    // Apply theme
    applyTheme(theme);
    
    // Update modal checkmarks
    document.querySelectorAll('.theme-option').forEach(option => {
        option.classList.remove('active');
        const check = option.querySelector('.theme-check');
        if (check) check.remove();
    });
    
    // Add active class and checkmark to selected option
    const selectedOption = Array.from(document.querySelectorAll('.theme-option')).find(opt => {
        return opt.onclick?.toString().includes(`'${theme}'`);
    });
    
    if (!selectedOption) {
        // Find by matching the theme in the onclick handler
        document.querySelectorAll('.theme-option').forEach(option => {
            const onclickStr = option.getAttribute('onclick') || '';
            if (onclickStr.includes(`'${theme}'`) || onclickStr.includes(`"${theme}"`)) {
                option.classList.add('active');
                const check = document.createElement('div');
                check.className = 'theme-check';
                check.innerHTML = iconHtml('check');
                option.appendChild(check);
            }
        });
    } else {
        selectedOption.classList.add('active');
        const check = document.createElement('div');
        check.className = 'theme-check';
        check.innerHTML = iconHtml('check');
        selectedOption.appendChild(check);
    }
}

function applyTheme(theme) {
    if (theme === 'dark') {
        document.body.classList.add('dark-mode');
    } else {
        document.body.classList.remove('dark-mode');
    }
}

// Initialize theme on page load
function initTheme() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    applyTheme(savedTheme);
}

// Call on page load - ensure it runs after DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initTheme);
} else {
    initTheme();
}

// Also call on window load to ensure everything is styled
window.addEventListener('load', function() {
    const savedTheme = localStorage.getItem('theme') || 'light';
    applyTheme(savedTheme);
});
