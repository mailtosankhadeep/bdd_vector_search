@login @authentication @smoke @high-priority @mobile @tablet
Feature: User Authentication and Login Functionality (Mobile/Tablet)
  As a user of SauceDemo application on mobile or tablet device
  I want to be able to login with valid credentials using touch interface
  So that I can access the shopping application on my mobile device

  Background:
    Given I am on the SauceDemo login page using a mobile or tablet device
    And the login form is displayed with mobile-optimized layout
    And touch targets are appropriately sized for mobile interaction

  @TC_LOGIN_001_MOBILE @positive @standard-user @touch-interface
  Scenario: Successful login with standard user credentials on mobile
    Given I have valid standard user credentials
    When I tap on the username field
    And I enter username "standard_user" using on-screen keyboard
    And I tap on the password field
    And I enter password "secret_sauce" using on-screen keyboard
    And I tap the Login button
    Then I should be redirected to the products page
    And I should see the products inventory in mobile layout
    And the page should be optimized for mobile viewing

  @TC_LOGIN_002_MOBILE @negative @invalid-username @mobile-validation
  Scenario: Login attempt with invalid username on mobile device
    Given I am on the login page using mobile browser
    When I tap on username field and enter "invalid_user"
    And I tap on password field and enter "secret_sauce"
    And I tap the Login button
    Then I should see an error message optimized for mobile display
    And I should remain on the login page
    And the error message should be easily readable on small screen

  @TC_LOGIN_004_MOBILE @negative @validation @empty-username @mobile-form
  Scenario: Login attempt with empty username field on mobile
    Given I am on the login page using mobile device
    When I leave the username field empty
    And I tap on password field and enter "secret_sauce"
    And I tap the Login button
    Then I should see mobile-optimized error message "Username is required"
    And I should remain on the login page
    And the error should be prominently displayed for mobile users

  @TC_LOGIN_005_MOBILE @negative @validation @empty-password @mobile-form
  Scenario: Login attempt with empty password field on mobile
    Given I am on the login page using mobile device
    When I tap on username field and enter "standard_user"
    And I leave the password field empty
    And I tap the Login button
    Then I should see mobile-optimized error message "Password is required"
    And I should remain on the login page

  @touch-interaction @mobile-ux
  Scenario: Mobile-specific touch interactions for login
    Given I am on the login page using a mobile device
    When I double-tap on the username field
    Then the field should be selected and keyboard should appear
    When I use swipe gestures to navigate
    Then the page should respond appropriately to touch gestures
    When I rotate the device from portrait to landscape
    Then the login form should adapt to the new orientation

  @tablet-specific @tablet-optimization
  Scenario: Tablet-optimized login experience
    Given I am on the login page using a tablet device
    When I interact with the login form using touch
    Then touch targets should be appropriately sized for tablet
    And the layout should make good use of tablet screen space
    And both portrait and landscape orientations should work well
    When I use multi-finger gestures
    Then the application should handle them gracefully

  @mobile-keyboard @virtual-keyboard
  Scenario: Virtual keyboard interaction on mobile
    Given I am on the login page using mobile device
    When I tap on the username field
    Then the virtual keyboard should appear
    And the page should adjust to accommodate the keyboard
    When I tap on the password field
    Then the keyboard should switch to secure input mode
    And password characters should be masked appropriately

  @accessibility-mobile @mobile-accessibility
  Scenario: Mobile accessibility for login functionality
    Given I am using the login page on a mobile device with accessibility features
    When I use voice-over or screen reader on mobile
    Then all form fields should be properly announced
    And touch targets should meet mobile accessibility guidelines
    When I use voice input to fill login fields
    Then the application should handle voice input appropriately

  @network-conditions @mobile-performance
  Scenario: Login performance on mobile network conditions
    Given I am using the login page on mobile with limited connectivity
    When I attempt to login on slow 3G connection
    Then the login process should handle network delays gracefully
    And appropriate loading indicators should be shown
    And the process should eventually complete successfully
    When network is temporarily unavailable
    Then appropriate offline messages should be displayed