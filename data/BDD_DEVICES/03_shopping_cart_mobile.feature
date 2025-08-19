@shopping-cart @cart-management @high-priority @mobile @tablet
Feature: Shopping Cart Management (Mobile/Tablet)
  As a user with items in my cart using mobile or tablet device
  I want to manage my cart contents using touch interface
  So that I can review and modify my selections efficiently on mobile

  Background:
    Given I am logged in as "standard_user" on mobile or tablet device
    And I have added items to my shopping cart using touch interactions

  @TC_CART_001_MOBILE @view-cart @smoke @mobile-layout
  Scenario: View shopping cart with items on mobile device
    Given I have added "Sauce Labs Backpack" to my cart using mobile
    When I tap on the shopping cart icon
    Then I should be navigated to the cart page with mobile layout
    And I should see "Sauce Labs Backpack" in mobile-optimized format
    And item details should be clearly visible on small screen
    And I should see touch-friendly "Checkout" and "Continue Shopping" buttons

  @TC_CART_002_MOBILE @quantity-management @touch-input @mobile-forms
  Scenario: Update item quantity in cart using touch on mobile
    Given I have "Sauce Labs Backpack" in my cart with quantity 1
    When I navigate to the cart page on mobile device
    And I tap on quantity field to open mobile input
    And I use virtual keyboard to change quantity to 2
    Then the quantity should be updated to 2
    And the total price should be recalculated with mobile feedback
    And the cart badge should reflect the new quantity

  @TC_CART_003_MOBILE @remove-item @positive @swipe-to-delete
  Scenario: Remove item from cart using mobile interaction
    Given I have "Sauce Labs Backpack" in my cart
    When I navigate to the cart page using mobile device
    And I swipe left on the cart item (if supported) or tap remove button
    Then the item should be removed with mobile-appropriate animation
    And the cart should update with touch-friendly feedback
    And the cart badge should decrease with visual confirmation

  @TC_CART_004_MOBILE @navigation @continue-shopping @mobile-workflow
  Scenario: Continue shopping from cart page on mobile
    Given I am on the cart page with items using mobile device
    When I tap the "Continue Shopping" button
    Then I should be navigated back to the products page
    And my cart contents should be preserved
    And mobile layout should be maintained throughout navigation

  @TC_CART_005_MOBILE @checkout @navigation @mobile-checkout
  Scenario: Navigate to checkout from cart on mobile
    Given I have items in my cart on mobile device
    And I am on the cart page
    When I tap the "Checkout" button
    Then I should be navigated to the mobile-optimized checkout page
    And the checkout form should be touch-friendly
    And my cart items should be carried forward clearly

  @mobile-cart-gestures @swipe-interactions @touch-ux
  Scenario: Mobile-specific cart gestures and interactions
    Given I have multiple items in my cart on mobile device
    When I use swipe gestures to scroll through cart items
    Then scrolling should be smooth and responsive
    When I use pinch-to-zoom on cart item images
    Then images should zoom appropriately for mobile viewing
    When I use long-press on cart items
    Then contextual actions should appear if implemented

  @mobile-cart-accessibility @touch-accessibility @voice-control
  Scenario: Mobile cart accessibility features
    Given I am using cart page on mobile with accessibility features enabled
    When I use voice-over or screen reader on mobile
    Then all cart information should be properly announced
    And cart actions should be accessible via assistive technology
    When I use voice commands to modify cart
    Then voice interactions should work appropriately
    And cart operations should provide audio feedback

  @tablet-cart-optimization @larger-mobile-screen
  Scenario: Tablet-optimized cart management
    Given I have items in my cart using tablet device
    When I view the cart page on tablet
    Then cart layout should utilize tablet screen space effectively
    And I should see more item details than on phone
    And touch targets should be sized appropriately for tablet use
    When I rotate tablet between orientations
    Then cart layout should adapt smoothly

  @mobile-cart-performance @touch-response-time
  Scenario: Mobile cart performance and responsiveness
    Given I am managing my cart on mobile device
    When I tap on cart actions (add, remove, update quantities)
    Then touch responses should be immediate (< 300ms)
    And visual feedback should confirm actions quickly
    And cart updates should not block the mobile interface
    When I perform rapid cart operations
    Then the mobile interface should remain responsive

  @cart-persistence-mobile @mobile-session
  Scenario: Mobile cart persistence across app states
    Given I have items in my cart on mobile device
    When I switch to another mobile app and return
    Then my cart contents should be preserved
    When I rotate the device during cart operations
    Then cart state should be maintained
    When I experience network interruption on mobile
    Then cart changes should be preserved when connection returns

  @mobile-cart-validation @real-time-mobile-feedback
  Scenario: Real-time cart validation on mobile
    Given I have items in my cart using mobile device
    When I modify quantities using mobile input methods
    Then cart totals should update in real-time with mobile-appropriate animations
    And validation should occur immediately with touch feedback
    When I attempt invalid operations
    Then mobile-specific error handling should provide clear feedback
    And error messages should be optimized for mobile viewing

  @quick-cart-access @mobile-convenience
  Scenario: Quick cart access and management on mobile
    Given I am shopping on mobile device
    When I tap the cart badge in mobile header
    Then I should get quick access to cart summary
    And cart information should be easily readable on mobile
    When I need to make quick cart changes
    Then mobile interface should enable efficient modifications
    And I should be able to proceed to checkout quickly