@products @inventory @catalog @medium-priority @mobile @tablet
Feature: Products Page and Inventory Management (Mobile/Tablet)
  As a logged-in user on mobile or tablet device
  I want to browse and interact with products using touch interface
  So that I can easily select items for purchase on my mobile device

  Background:
    Given I am logged in as "standard_user" on mobile or tablet device
    And I am on the products page with mobile-optimized layout
    And the product inventory is displayed in mobile-friendly format

  @TC_PRODUCTS_001_MOBILE @smoke @page-load @mobile-layout
  Scenario: Products page loads correctly on mobile after login
    Given I have successfully logged in on mobile device
    When I navigate to the products page
    Then the page title should contain "Products"
    And the product cards should be displayed in single column for mobile
    And the sorting dropdown should be touch-friendly
    And all product elements should be easily tappable

  @TC_PRODUCTS_002_MOBILE @sorting @name-ascending @touch-interaction
  Scenario: Sort products by name A to Z using touch on mobile
    Given I am on the products page with mobile device
    When I tap on the sorting dropdown
    And I select "Name (A to Z)" option by touching
    Then the products should be sorted alphabetically from A to Z
    And the mobile layout should adapt to show results clearly
    And scrolling should work smoothly after sorting

  @TC_PRODUCTS_006_MOBILE @cart @add-item @positive @touch-interface
  Scenario: Add single product to shopping cart using touch
    Given I am on the products page using mobile device
    And my cart is empty
    When I tap on "Sauce Labs Backpack" product area
    And I tap the "Add to cart" button
    Then the button text should change to "Remove"
    And the cart badge should show "1" in mobile header
    And touch feedback should confirm the action

  @TC_PRODUCTS_007_MOBILE @cart @add-multiple @touch-efficiency
  Scenario: Add multiple products to cart on mobile device
    Given I am on the products page using mobile device
    And my cart is empty
    When I scroll to view different products
    And I tap "Add to cart" on "Sauce Labs Backpack"
    And I scroll to find "Sauce Labs Bike Light"
    And I tap "Add to cart" on "Sauce Labs Bike Light"
    Then the cart badge should show "2"
    And the mobile interface should provide clear feedback

  @TC_PRODUCTS_009_MOBILE @navigation @product-details @mobile-navigation
  Scenario: Navigate to product details using touch on mobile
    Given I am on the products page using mobile device
    When I tap on the "Sauce Labs Backpack" product image or name
    Then I should navigate to the product details page
    And the product details should be optimized for mobile viewing
    And there should be a clear back button accessible by touch
    And the page should fit mobile screen without horizontal scrolling

  @touch-gestures @mobile-ux @swipe-interactions
  Scenario: Mobile-specific touch gestures for product browsing
    Given I am on the products page using mobile device
    When I swipe down to scroll through products
    Then the scrolling should be smooth and responsive
    When I use pinch-to-zoom on product images
    Then the images should zoom appropriately for mobile
    When I swipe left or right on product cards
    Then swipe gestures should work if implemented

  @mobile-sorting @touch-interface @dropdown-mobile
  Scenario: Mobile-optimized sorting interface
    Given I am on the products page using mobile device
    When I tap on the sorting dropdown
    Then the dropdown should expand in mobile-friendly manner
    And sorting options should be easily tappable
    And the dropdown should not be obscured by mobile keyboard
    When I select a sorting option
    Then the dropdown should close and products should resort

  @tablet-specific @tablet-layout @larger-screen-mobile
  Scenario: Tablet-optimized product browsing
    Given I am on the products page using tablet device
    When I view the product inventory
    Then product cards should be optimized for tablet screen size
    And I should see more products per row than on phone
    And touch targets should be sized appropriately for tablet
    When I rotate between portrait and landscape
    Then the layout should adapt accordingly

  @mobile-performance @touch-response @loading
  Scenario: Mobile performance for product page interactions
    Given I am on the products page using mobile device
    When I tap on various interactive elements
    Then touch responses should be immediate (< 300ms)
    And loading states should be clearly indicated
    And the page should remain responsive during operations
    When I scroll quickly through products
    Then images should load progressively without blocking UI

  @mobile-cart-management @quick-actions
  Scenario: Quick cart management on mobile
    Given I am on the products page using mobile device
    And I have added items to cart
    When I tap the cart icon in mobile header
    Then I should get quick access to cart information
    And cart operations should be optimized for touch
    When I return to products page
    Then my cart state should be preserved
    And cart badge should remain visible and accessible

  @accessibility-mobile @touch-accessibility
  Scenario: Mobile accessibility for product interactions
    Given I am using the products page on mobile with accessibility features
    When I use voice-over or screen reader
    Then all product information should be properly announced
    And touch targets should meet mobile accessibility guidelines (44px minimum)
    When I use voice commands to interact with products
    Then voice interactions should work appropriately
    And product actions should be accessible via assistive technology

  @network-mobile @mobile-connectivity @offline
  Scenario: Product browsing with limited mobile connectivity
    Given I am on the products page using mobile with limited data
    When I browse products on slow mobile connection
    Then essential product information should load first
    And images should load progressively
    And the interface should remain usable during loading
    When connectivity is temporarily lost
    Then previously loaded content should remain accessible