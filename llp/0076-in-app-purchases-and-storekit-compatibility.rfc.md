# LLP 0076: In-App Purchases, Subscriptions, and StoreKit Compatibility

**Type:** RFC
**Status:** Draft
**Systems:** Distribution, SDK, Security, Account, Developer Experience, Monetization
**Author:** Charlie Cheever / Claude
**Date:** 2026-04-09
**Revised:** 2026-07-25
**Related:** LLP 0002, LLP 0004, LLP 0009, LLP 0020, LLP 0021, LLP 0022, LLP 0061, LLP 0075, LLP 0102, LLP 0119, LLP 0141

> **Direction note (2026-07-25):** The native IAP service and wire/capability
> contract are framework-neutral. Exact receives the primary binding under
> Active LLP 0141; Expo/React Native, StoreKitCompat, and other language SDKs
> are adapters over the same authority.

## Summary

This RFC defines Exposé's in-app purchase (IAP), subscription, and payment processing infrastructure, including a StoreKit-compatible compatibility layer for iOS developers porting developer-owned source via LLP 0061 and LLP 0119.

The central product decision, which colors every other part of the design:

> **Exposé takes a 4.7% platform fee on IAP revenue. Developers keep 95.3%.**

This is a direct rejection of the 30% "platform tax" that Apple and Google charge. 4.7% is chosen to be:

- High enough to cover credit card processing (~2.5-3%), fraud protection (~0.5%), and a small sustainability margin for Exposé's payment infrastructure.
- Low enough to be a meaningful statement that Exposé is not monetizing developers at predatory rates.
- A specific number, not a round 5%, signaling that it was calculated against actual costs rather than set to maximize extraction.
- Low enough that developers have no reason to work around it by using alternative payment processors, while still being a legitimate business-sustaining fee.

Additionally — and this is the stronger political statement — **Exposé allows developers to use any payment processor they choose.** A developer who prefers Stripe, Adyen, PayPal, cryptocurrency, or a regional payment processor can integrate it directly, bypassing Exposé's IAP system entirely. In that case, Exposé takes 0% and has no claim on the transaction. The developer owns their payment relationship with the user.

The 4.7% fee is for developers who want to use Exposé's built-in IAP, which handles: payment processing, receipt generation, refund handling, subscription lifecycle, cross-device entitlement sync, family sharing, regional taxes, and the StoreKit compatibility layer. That bundle of services is worth 4.7% to many developers. Some will prefer to roll their own; both paths are first-class.

Other key design points:

1. **StoreKit-compatible API via source porting.** iOS developers can include `<StoreKit/StoreKit.h>` in Objective-C code or `import StoreKit` in Swift, compile for Expose, and preserve the common IAP shape. Some apps will need migration recipes for receipts, refunds, family sharing, product metadata, or Apple-service-specific assumptions.
2. **Native Exposé IAP API for non-iOS developers.** A framework-neutral
   service with an Exact-first binding plus Expo/React Native, Swift, Rust,
   C++, and Zig adapters.
3. **Receipts are cryptographically signed by Exposé's payment backend** with a format that is clearly different from Apple's (to avoid confusion) but carries equivalent semantic information.
4. **Subscription management is first-class** with support for introductory pricing, promotional offers, family sharing, grace periods, and billing retry.
5. **Sandbox testing** via an Exposé sandbox environment that simulates the full IAP lifecycle without real money.
6. **Ad networks are supported but not required.** Exposé provides a native ad SDK shim that developers can integrate with their preferred ad network. No lock-in.
7. **Analytics and crash reporting** are provided as optional first-party services with privacy-preserving defaults.

## Motivation

### Why IAP matters

In-app purchases are the dominant monetization model for mobile apps. Games, subscription services, productivity apps, dating apps — most of the mobile economy runs on IAP revenue. A mobile OS that cannot handle IAP well is not a serious platform for any developer trying to make money.

The App Store and Play Store approach — a 30% platform fee with strict enforcement — has been a source of significant friction in the mobile industry. Epic sued Apple; Netflix, Spotify, and many others have abandoned IAP on iOS and Android to avoid the fee. Regulators in the EU, US, and South Korea have moved to force alternative payment processors. The market is actively rejecting the 30% model.

### Why iOS porting needs StoreKit

Per LLP 0061 and LLP 0119, Exposé's iOS source compatibility layer lets developers recompile developer-owned iOS source with targeted changes. But compatibility for UIKit and Foundation is not enough if StoreKit — the framework iOS apps use for IAP — is missing. A game ported from iOS still has to monetize. If it cannot preserve the common shape of its existing StoreKit code, the developer may have to rewrite the entire payment flow for Exposé, which is a significant barrier that defeats the purpose of source compatibility.

The answer: provide a StoreKit-compatible layer that lets common iOS IAP code compile and run on Exposé with a familiar API surface. Underneath, it translates to Exposé's native IAP system, while LLP 0119's source-port tooling surfaces migration recipes or explicit failures for Apple-service-specific assumptions.

### Why 4.7%

Exposé's principles (LLP 0004) commit to "your device, your rules" and to being "beautiful and intentional, not extractive." A 30% platform fee is extractive. A 0% fee is philosophically pure but economically unsustainable — payment processing has real costs (Stripe charges 2.9% + 30¢ per transaction, for instance) and Exposé needs to pay for its payment infrastructure.

4.7% threads the needle:

- **Covers credit card processing** (roughly 2.5-3%).
- **Covers fraud protection** (roughly 0.5%, because Exposé pays processors for fraud screening).
- **Covers operational costs** of running the payment backend, receipt signing, subscription management.
- **Leaves a small sustainability margin** so the payment infrastructure doesn't lose money.
- **Is clearly not extractive** — no reasonable person can argue that 4.7% is exploiting developers when Apple takes 30%.
- **Is a specific number** chosen by looking at actual costs, which is a more honest message than "we rounded to 5%."

Competitors:
- Apple App Store: 30% (15% for small business / subscriptions > 1 year)
- Google Play: 30% (15% for first $1M / subscriptions > 1 year)
- Microsoft Store: 12% for games, 15% for apps
- Epic Games Store: 12%
- Steam: 30% (20% after $50M)
- Gumroad: 10% flat
- Itch.io: 0-10% developer's choice
- Direct via Stripe: ~3% (payment processing only)
- **Exposé: 4.7%**

4.7% is competitive with the most developer-friendly platforms, below every mainstream mobile alternative by a wide margin, and transparently connected to actual processing costs.

## Design

### The two paths: Exposé IAP and alternative processors

The top-level design choice is that developers have two paths for monetization:

**Path A: Exposé native IAP (4.7% fee)**

The developer integrates Exposé's IAP API. Exposé handles:
- Payment processing (Visa, Mastercard, Amex, regional cards)
- Fraud screening
- Tax calculation and remittance (VAT, GST, US sales tax in applicable states)
- Receipt generation and signing
- Refund handling
- Subscription lifecycle (renewals, cancellations, grace periods, billing retry)
- Entitlement sync across the user's devices
- Family sharing (subscriptions shared with family members)
- StoreKit compatibility layer for iOS ports
- Customer support escalation (for payment disputes)

In return, Exposé takes 4.7% of the transaction.

**Path B: Developer-chosen payment processor (0% fee)**

The developer integrates Stripe, Adyen, PayPal, a regional processor, or any other payment system directly. The app opens an in-app browser or a native payment UI, the user pays the developer, and Exposé has no involvement.

In this case:
- Exposé takes 0%
- The developer is fully responsible for payment processing, fraud, tax, receipts, subscriptions, family sharing — everything
- The developer keeps the direct payment relationship with the user
- Exposé's IAP APIs are not used (no StoreKit compatibility in this flow)
- The app may freely advertise that it uses direct payments

**Critical: Exposé does not prevent, discourage, or penalize Path B.** The app is not labeled "risky" or "alternative payment." There is no warning screen before launching an external payment flow. There is no requirement to offer Exposé IAP as an option alongside the alternative processor. The developer chooses.

This is the philosophical core of the design: Exposé is not competing with Stripe. Exposé's IAP is a service some developers will prefer because it bundles convenience, but it is not the only allowed path. Forcing developers through Exposé IAP would be the kind of anti-competitive behavior we explicitly reject.

### Who gets to use Exposé IAP

Any developer signed into the Exposé developer program can use Exposé IAP. The developer program:

- Has a nominal annual fee (to be decided — possibly $0, possibly $99/year like Apple, probably closer to $0)
- Verifies the developer's identity (real name, business name, tax ID where applicable)
- Requires the developer to accept Exposé's payment terms (which include the 4.7% fee)
- Provides access to the payment backend, sandbox environment, dashboards, and analytics

Self-signed and identity-bound developers (LLP 0020 trust tiers) can use Exposé IAP. Unsigned developers cannot — payments require a real identity for tax, fraud, and dispute reasons.

### The native Exposé IAP API

The native API is defined independently of any UI framework. Its Exact binding
is the recommended path for apps written for Exposé from scratch; the Expo SDK
binding exposes the same service to the secondary tier.

```tsx
import { IAP } from '@expose/iap';

// Declare products in the app manifest
// (these match the products defined in the developer dashboard)
const PRODUCTS = {
  coins_100: 'com.example.coins.100',
  coins_500: 'com.example.coins.500',
  remove_ads: 'com.example.removeads',
  premium_monthly: 'com.example.premium.monthly',
};

// Fetch products from the store
const products = await IAP.fetchProducts(Object.values(PRODUCTS));

// Purchase a product
try {
  const transaction = await IAP.purchase(PRODUCTS.coins_100);
  // transaction.id, transaction.receipt, transaction.productId, etc.
  await unlockContent(transaction);
  await IAP.finishTransaction(transaction);
} catch (err) {
  // User cancelled, payment failed, etc.
}

// Restore past purchases (important for non-consumables)
const restored = await IAP.restorePurchases();

// Check subscription status
const subscriptionInfo = await IAP.getSubscriptionInfo(PRODUCTS.premium_monthly);
if (subscriptionInfo.active) {
  // subscriptionInfo.expiresAt, subscriptionInfo.willAutoRenew, etc.
}

// Receipt validation (server-side is recommended)
const receiptValid = await IAP.validateReceipt(transaction.receipt);
```

**Product types:**

- **Consumable:** Purchased repeatedly (coins, power-ups, gems). Not restored on reinstall.
- **Non-consumable:** Purchased once, owned forever (unlock features, remove ads). Restored on reinstall.
- **Auto-renewable subscription:** Recurring charge (monthly, yearly, custom). Subscription state is synced across devices.
- **Non-renewing subscription:** Fixed-duration access that does not auto-renew (3-month premium, annual membership). Developer tracks expiration.

**Key properties:**

- Products are declared in the developer dashboard and in the app manifest. The app cannot create arbitrary products at runtime — this prevents fraud and confuses users.
- Prices are set in the developer dashboard, converted to user-local currency using up-to-date exchange rates, and displayed localized.
- Transactions are processed by Exposé's payment backend. The app never touches raw card data.
- Receipts are signed by Exposé's payment backend with the Exposé IAP signing key (LLP 0068's key hierarchy).
- `finishTransaction` is required for consumables; Exposé retains the transaction record regardless.

### StoreKit compatibility layer

For iOS apps ported from developer-owned source via LLP 0061 and LLP 0119, Expose provides a StoreKit-compatible API. Developers include `<StoreKit/StoreKit.h>` in Objective-C code or `import StoreKit` in Swift. The common purchase, restore, subscription, and transaction-observer shapes should compile with modest adaptation.

This is source compatibility, not an Apple commerce clone. The Expose build links against `libexpose-storekit-compat` and translates to Expose IAP. If app code depends on Apple receipt formats, App Store server validation, App Store Connect product behavior, Family Sharing edge cases, or exact StoreKit Testing semantics, the source-port workflow should surface a migration recipe or a build/test failure rather than silently pretending parity.

The supported StoreKit surface:

**StoreKit 1 (legacy SKPaymentQueue-based API):**
- `SKProductsRequest`, `SKProductsResponse`
- `SKProduct`, `SKProductSubscriptionPeriod`, `SKProductDiscount`
- `SKPaymentQueue`, `SKPaymentTransaction`, `SKPaymentTransactionObserver`
- `SKPaymentQueue.finishTransaction(_:)`, `restoreCompletedTransactions()`
- `SKReceiptRefreshRequest` for receipt refresh

**StoreKit 2 (Swift-native API, iOS 15+):**
- `Product.products(for:)`
- `Product.purchase(options:)`
- `Transaction.current(for:)`, `Transaction.latest(for:)`, `Transaction.all`
- `Transaction.updates` (async sequence of transaction updates)
- `Product.SubscriptionInfo`, `Product.SubscriptionInfo.RenewalState`
- `AppStore.showManageSubscriptions(in:)`

**StoreKit Testing:**
- `StoreKitTest.Session` for sandbox testing
- Storefront overrides for testing different regions
- Transaction manipulation for testing edge cases

**What is NOT supported:**

- `AppStoreConnectAPI` — Apple-specific, handled by Exposé's developer dashboard instead
- Apple-specific promotional offers via App Store Connect (Exposé has its own promotional offer system with similar semantics)
- `SKAdNetwork` — iOS-specific attribution framework; Exposé does not mirror this
- `SKCloudServiceController` — iOS-specific for Apple Music access
- Apple-specific receipt validation against Apple's servers (receipts are validated against Exposé's servers)

When an iOS app is compiled against Expose's StoreKit layer, API calls are translated to the Expose native IAP API under the hood. The build system links against `libexpose-storekit-compat` instead of Apple's framework. The goal is to keep ordinary purchase flow changes small and reviewable, not to guarantee unchanged behavior for every Apple-specific commerce edge case.

### Receipt format

StoreKit on iOS uses a specific receipt format (a PKCS#7 container with an ASN.1 payload). Apple's receipts are validated either on-device (via Apple's public key) or against Apple's servers.

Exposé defines its own receipt format. It is clearly different from Apple's (different magic bytes, different payload structure) but carries equivalent semantic information:

```
ExposeReceipt {
  version: u32,
  receipt_type: ReceiptType,      // Purchase, Restore, Renewal, Refund
  transaction_id: String,
  original_transaction_id: String, // Same as transaction_id unless this is a renewal
  product_id: String,
  purchase_date: Timestamp,
  quantity: u32,
  app_id: String,                  // Which app this purchase is for
  user_id: String,                 // Opaque user identifier (not account email)
  device_id: Option<String>,       // Which device made the purchase
  expires_date: Option<Timestamp>, // For subscriptions
  is_in_intro_offer_period: bool,
  is_in_trial_period: bool,
  cancellation_date: Option<Timestamp>,
  cancellation_reason: Option<CancellationReason>,
  grace_period_expires_date: Option<Timestamp>,
  subscription_group_id: Option<String>,
  web_order_line_item_id: Option<String>,
  promotional_offer_id: Option<String>,
  environment: Environment,        // Production or Sandbox
  signature: Bytes,                 // Signed by Exposé IAP signing key
  signing_cert_chain: Vec<Bytes>,   // Certificate chain for verification
}
```

The receipt is serialized as a compact binary format (probably CBOR or a Protocol Buffers equivalent) and wrapped in a signed envelope. Apps can validate receipts on-device using Exposé's IAP public key (which ships with the OS and is verified via dm-verity per LLP 0068) or server-side by making a request to `https://iap.expose.dev/validate`.

For iOS developers, the StoreKit compatibility layer exposes the receipt as a `Data` blob that matches the shape Apple's APIs return. Developers' existing receipt parsing code can be adapted with a small compile-time flag — typically a 10-20 line change — to use Exposé's receipt format instead of Apple's.

**Receipt refresh.** Apple's API has `SKReceiptRefreshRequest` to refresh the receipt from Apple's servers. Exposé's equivalent refreshes the receipt from Exposé's servers, returning the current state of all the user's transactions for this app.

### Subscription management

Subscriptions are the hardest part of IAP and the most lucrative for developers. Exposé provides first-class support:

**Subscription groups.** Multiple related subscriptions (e.g., Basic, Premium, Pro) belong to a subscription group. The user can be subscribed to only one at a time within a group; upgrading from Basic to Premium swaps immediately, and downgrading takes effect at the next renewal.

**Billing cycles.** Weekly, monthly, quarterly, biannual, yearly. Custom cycles (e.g., 60 days) supported for specific use cases.

**Introductory pricing.** "First month free" or "First month $0.99 then $9.99/month." Handled by the payment backend — the developer configures the intro offer in the dashboard and Exposé enforces it.

**Promotional offers.** Developers can offer discounts to existing or lapsed subscribers via signed promotional offer codes. The offer is attached to the purchase request and verified server-side.

**Free trials.** Subscribers can start with a free trial period (7 days, 14 days, 30 days — developer configurable). Exposé tracks trial eligibility (a user cannot keep starting new trials indefinitely).

**Family sharing.** Subscriptions can be shared with up to N family members (default 6, configurable per app). All members see the subscription as active on their devices. Handled via the Exposé account system (LLP 0058 Step 21) and family group membership.

**Grace periods.** When a renewal payment fails, the subscription enters a grace period (typically 16 days) during which the user still has access while Exposé retries billing. Developers see the grace period state via the API.

**Billing retry.** Exposé's payment backend retries failed charges according to a configurable schedule (e.g., every 3 days for 16 days). If all retries fail, the subscription is terminated.

**Cancellation.** Users can cancel subscriptions through Settings → Subscriptions or through the app's UI (apps are required to provide a "Manage Subscription" link that deep-links to the system UI). Cancellation takes effect at the end of the current period; the user retains access until then.

**Refunds.** Users can request refunds through Settings → Purchase History. Requests are reviewed by Exposé's support team with standard policies (accidental purchase, non-working product, etc.). Automatic refunds for subscription cancellations within the first 48 hours.

**Upgrades and downgrades.** Within a subscription group, users can upgrade or downgrade. Upgrades take effect immediately with prorated credit; downgrades take effect at the next renewal.

**Cross-device sync.** Subscription state is synced across all of the user's Exposé devices via the account system. The same subscription is valid on phone, tablet, and eventually other Exposé devices.

### Sandbox environment

The Exposé sandbox environment lets developers test IAP without real money. It is a complete replica of the production environment with a few key differences:

- **No real charges.** All payments go through a simulated processor that never actually bills.
- **Accelerated subscription periods.** A "monthly" subscription renews every 5 minutes in sandbox so developers can test renewal logic without waiting 30 days. Configurable.
- **Forced failure scenarios.** Developers can trigger specific failure modes — declined card, expired card, insufficient funds, 3DS authentication challenge, fraud flag, refund.
- **Multiple sandbox users.** Developers can create multiple test accounts to test user-specific flows.
- **Environment indicator.** Sandbox receipts have `environment: Sandbox` so the developer's code can distinguish.

Sandbox access is free and unlimited for registered developers.

### Dashboard and reporting

Developers see their IAP metrics in the Exposé developer dashboard:

- Revenue by product, time period, region
- Transaction volume
- Refund rate
- Subscription metrics: MRR, ARPU, churn, LTV, trial conversion rate
- Failed payment reasons
- Geographic breakdown
- Tax breakdown (net of VAT, etc.)

Dashboard data is real-time (or near-real-time). Historical data is available via export.

### Tax handling

Exposé's payment backend handles sales tax, VAT, GST, and other transaction taxes for the developer:

- **EU VAT** — collected at the destination-country rate, remitted to EU tax authorities on the developer's behalf. The developer does not need to register for VAT in every EU country.
- **US sales tax** — collected in states with applicable digital goods tax laws (currently 35+ states), remitted to each state.
- **Other jurisdictions** — Australia GST, UK VAT, Canadian PST/GST, Japanese Consumption Tax, etc.

Taxes are deducted from the gross transaction amount before the 4.7% fee is calculated. So if a user pays $9.99 in a state with 6% tax:
- Gross: $9.99
- Tax: $0.60
- Net: $9.39
- Exposé fee: 4.7% of $9.39 = $0.44
- Developer receives: $8.95

Tax handling is the single most valuable service Exposé IAP provides that developers would have to implement themselves if they used a direct payment processor. For developers serving international markets, tax compliance is a significant engineering and legal burden.

### Refund handling

Users can request refunds through Settings → Purchase History. Requests go to Exposé support for review. Standard refund policies:

- **Within 48 hours of purchase:** Automatic refund on request, no questions asked.
- **Within 14 days of purchase:** Refund granted unless the user has significantly used the product (e.g., completed a game that was purchased once).
- **Within 90 days of purchase:** Refund granted only with a valid reason (non-working product, accidentally charged twice, etc.).
- **Beyond 90 days:** Refund only for exceptional circumstances (disputed chargeback, fraud).

Developers are notified of refunds via a webhook. Consumables that have been refunded should be revoked by the developer (server-side accounting); non-consumables and subscriptions are revoked automatically.

Refunds are debited from the developer's account. The 4.7% fee on the original transaction is also refunded to the developer.

### Alternative payment processors (Path B)

Developers who don't want to use Exposé IAP can integrate any payment processor they choose. The typical flow:

1. The app presents a "Buy" button
2. When tapped, the app opens an in-app browser (via the Exposé WebView system, to be designed in a future LLP) or launches an external URL
3. The user completes payment on the developer's web page or third-party payment flow
4. The developer's backend confirms the payment and notifies the app
5. The app unlocks the purchased content

Alternatively, native payment SDKs (Stripe, Adyen) can be integrated directly, with the payment UI rendered natively in the app.

**Exposé provides:**
- No impediments to this flow
- No warnings to users that this is "unsafe" or "alternative"
- No requirement to also offer Exposé IAP
- No review of the app's payment integration (beyond general security review)

**Exposé does not provide:**
- StoreKit compatibility for non-Exposé IAP flows (the developer is on their own for their payment integration)
- Tax handling
- Receipt signing
- Subscription management
- Cross-device sync
- Family sharing

These are the services developers are trading away when they choose Path B. For many developers (particularly those already using Stripe for web billing), the trade is worth it.

**The political position:** Exposé explicitly rejects any attempt to steer users away from alternative payment flows. An app using Stripe for subscriptions is a first-class Exposé app. The Directory listings do not flag them. System UI does not warn about them. The developer is in control.

### Ad networks

Many mobile apps, especially games, monetize primarily or exclusively via advertising. Exposé supports ad networks but does not bundle its own.

**What Exposé provides:**
- A native ad SDK adapter layer that exposes common ad formats (banner, interstitial, rewarded video, native ads) to apps
- Integration points for ad networks (AdMob, Unity Ads, ironSource, AppLovin, Meta Audience Network, etc.)
- Privacy-respecting defaults: no persistent cross-app tracking, limit ad tracking by default, transparent permission for ad personalization
- IDFA-equivalent advertising identifier — randomized per app, user-resettable, opt-in for cross-app tracking

**What Exposé does not do:**
- Ship an ad network as part of the OS
- Take a cut of ad revenue (ad networks pay developers directly)
- Enforce which ad networks can be used
- Mandate specific ad formats or frequency

Ad networks like AdMob and Unity Ads need to port their SDKs to Exposé (ARM64 Linux). This is an engineering effort on the ad network side, not on Exposé's. In the meantime, developers can use HTML5 ad tags via WebView or can embed ad network SDKs built for Linux if they exist.

### Analytics and crash reporting

Game and app developers depend on analytics (DAU, retention, funnels, ARPU) and crash reporting (Crashlytics, Sentry, Bugsnag). Exposé may provide optional first-party services for both, but their collection and consent model is governed by LLP 0102 rather than by payment infrastructure alone.

**Exposé Analytics (first-party, opt-in by developer):**
- Standard app metrics: launches, DAU, MAU, session length, retention
- Custom events declared by the developer
- Funnel analysis
- Cohort analysis
- Real-time dashboards in the developer portal

**Privacy model:**
- User data is anonymized at the device level
- No cross-app tracking without explicit user consent
- Data aggregation happens before leaving the device where possible
- Users can opt out of all app analytics in Settings → Privacy → App Analytics
- GDPR, CCPA, and similar regulations are complied with by default

**Exposé Crash Reports:**
- Automatic crash detection and symbolication
- Stack traces grouped by signature
- Device and OS version breakdown
- Session context (what the user was doing)
- User-reported crashes via the system-level feedback mechanism

**Privacy model:**
- Crash reports do not contain user data beyond what is strictly necessary for debugging
- Personally identifiable information is redacted automatically
- Users can opt out of crash reporting

Third-party alternatives (Crashlytics, Sentry, etc.) are fully supported. Exposé's offerings are conveniences, not mandates.

### Developer commission on refunds

When a refund is issued, the 4.7% platform fee is also refunded. The developer is made whole (minus any transaction that Exposé has already remitted to tax authorities, which is non-refundable).

When a chargeback occurs (user disputes a charge with their card issuer and wins), the chargeback is debited from the developer's account along with a chargeback fee (typically $15, passed through from the card network). The 4.7% platform fee is refunded along with the original transaction.

### Payout schedule

Developers are paid monthly. Payments are initiated on the 15th of each month for the previous month's net revenue (after refunds, taxes, and the 4.7% fee).

Minimum payout: $100. Balances below the minimum roll over to the next month. Payment methods: direct bank transfer (ACH in the US, SEPA in EU, equivalent elsewhere), PayPal, wire transfer for large amounts.

International payouts are subject to currency conversion; Exposé uses mid-market exchange rates and does not mark up the conversion.

## Implementation plan

### Phase 1: Native IAP API and payment backend (Step 19-21 timeframe)

- [ ] Exposé IAP API definition (native, Expo SDK binding)
- [ ] Payment backend infrastructure (Stripe-powered initially, with direct processor integration later)
- [ ] Receipt format, signing, and verification
- [ ] Transaction storage and query
- [ ] Developer dashboard (products, transactions, basic metrics)
- [ ] Sandbox environment
- [ ] Tax handling integration (Stripe Tax, Avalara, or similar)
- [ ] First real IAP transaction in sandbox
- [ ] First real IAP transaction in production

### Phase 2: Subscription management (Step 21-22 timeframe)

- [ ] Subscription product type
- [ ] Subscription groups and tiers
- [ ] Auto-renewal, grace period, billing retry
- [ ] Introductory pricing and free trials
- [ ] Promotional offers
- [ ] Family sharing integration with account system
- [ ] Cross-device subscription sync via LLP 0022
- [ ] Upgrade, downgrade, cancellation flows
- [ ] Manage Subscriptions system UI

### Phase 3: StoreKit compatibility (Step 21-23 timeframe, in parallel with LLP 0061)

- [ ] StoreKit 1 API shim (`SKPaymentQueue`, `SKProduct`, etc.)
- [ ] StoreKit 2 API shim (`Product.purchase`, `Transaction.updates`, etc.)
- [ ] StoreKit Testing support
- [ ] Receipt format translation for iOS code
- [ ] Source-port migration recipes for receipt validation, product metadata, restore flows, and subscription management
- [ ] `expose ios build` diagnostics for unsupported Apple-specific StoreKit assumptions
- [ ] Documentation: "Porting your iOS IAP to Exposé"
- [ ] Reference port of an open-source iOS app with StoreKit integration

### Phase 4: Refund handling, payouts, tax compliance (Step 22+ timeframe)

- [ ] Refund request flow in Settings → Purchase History
- [ ] Refund review process and support tooling
- [ ] Automatic refund for cancellations within 48 hours
- [ ] Refund webhooks for developers
- [ ] Developer payout automation
- [ ] Tax registration and remittance in key jurisdictions (EU, US states, UK, Canada, Australia, Japan)

### Phase 5: Alternative payment processor support (Step 22+ timeframe)

- [ ] Document the "direct payment" path
- [ ] Ensure no system-level friction
- [ ] Test with Stripe, PayPal, and at least one regional processor
- [ ] Publish developer guidance on trade-offs (what you give up with Path B)
- [ ] Ensure Directory review does not discriminate against Path B apps

### Phase 6: Ad network integration (Step 23+ timeframe)

- [ ] Native ad SDK adapter layer
- [ ] Privacy-respecting advertising identifier
- [ ] Work with major ad networks (AdMob, Unity Ads, AppLovin) on Exposé ports
- [ ] Documentation for developers on integrating ad networks

### Phase 7: Analytics and crash reporting (Step 23+ timeframe)

- [ ] First-party analytics service with privacy-respecting defaults
- [ ] First-party crash reporting with symbolication
- [ ] Integration with developer dashboard
- [ ] Support for third-party services (Sentry, Crashlytics)

## Open questions

1. **Which payment processor powers Exposé IAP on the backend?** Stripe is the obvious choice for ease of integration and wide geographic coverage. Adyen is an alternative. Direct integration with Visa/Mastercard is theoretically possible but would require significant additional engineering and compliance work. Recommendation: start with Stripe, reevaluate at scale.

2. **Regional tax compliance.** Registering for VAT/GST in every jurisdiction is a significant legal and operational burden. Exposé may need to work with a provider (like Stripe Tax or Avalara) initially and build in-house capability as volume grows.

3. **Developer program fee.** Do we charge $0, $99, $250, or something else for the developer program? Apple's $99/year is the norm; Google's $25 one-time fee is the floor. Our stance is philosophical: should developers pay to develop for Exposé at all? Probably $0 for individuals, possibly a small fee for organizations with complex verification needs. Decision deferred.

4. **Refund policy specifics.** The 48-hour / 14-day / 90-day windows are starting points, not settled policy. They should be informed by actual refund request patterns once the system is live.

5. **Subscription family sharing implementation.** Linking a subscription to a family group is straightforward; ensuring the developer gets accurate revenue attribution when multiple family members use the same subscription is less straightforward. Needs careful design.

6. **Promotional offer cryptographic model.** Apple's promotional offers use a signed offer code mechanism that prevents replay. Exposé needs an equivalent that is secure against forging and replay attacks while being easy for developers to implement.

7. **StoreKit Testing compatibility.** Apple's StoreKit Testing framework is a specific product. Replicating it fully requires simulating Apple's exact error behaviors. How close do we need to get to "bit-for-bit compatible" vs. "good enough that most tests pass"?

8. **Currency coverage.** Which currencies does Exposé IAP support initially? USD, EUR, GBP, JPY, CAD, AUD are the easy start. Emerging market currencies (BRL, INR, MXN, etc.) have specific compliance needs.

9. **Subscription upgrade/downgrade proration.** Apple's model is specific and developers are familiar with it. Should Exposé match Apple's behavior exactly or design a cleaner model? The tension is "developer familiarity" vs. "philosophical clarity."

10. **Alternative payment processor integration — do we help?** Exposé could provide a bundled "Stripe on Exposé" SDK that makes Stripe integration a one-line addition. Technically easy; philosophically interesting because it blurs the line between Exposé-provided and developer-chosen. Recommendation: provide a reference integration as example code, not as a first-class SDK.

11. **Handling of chargebacks that indicate fraud.** When a user's card is disputed, is it fraud on the user's part (they actually made the purchase and are trying to cheat the developer)? Fraud on the merchant's part (the developer sold something fake)? A mistake? Exposé needs a dispute review process that is fair to both parties.

12. **Tax nexus and developer residency.** US developers, EU developers, and developers in other jurisdictions have different tax situations. Exposé's payout system needs to handle the developer's local tax situation as well as the buyer's. This is a significant compliance project.

## Commitment tests

As with other foundational RFCs, this design should be verifiable against specific commitments:

1. **4.7% is the full platform fee.** No hidden fees, no additional percentage points for regional processing, no "premium plan" for features that should be included. The 4.7% includes everything in Path A.

2. **Alternative payment processors are first-class.** Test: an app using Stripe for subscriptions is approved by the Directory review process without friction. No labels, no warnings, no second-class treatment.

3. **StoreKit compatibility covers the common case.** Test: at least three shipping iOS apps with StoreKit integration can be ported to Exposé with fewer than 50 lines of change to their IAP code.

4. **Sandbox testing works end-to-end.** Test: a developer can sign up for the developer program, create a product, run the full purchase-refund-renew-cancel lifecycle in sandbox, and see the results in the dashboard, all within 30 minutes.

5. **Payment backend latency is reasonable.** Test: a purchase flow completes (from "Buy" tap to receipt received) in under 5 seconds on a reasonable network connection. Subscription renewals happen in the background without user interaction.

6. **Family sharing is supported from day one, not added later.** Test: a subscription purchased on one family member's device is visible and usable on another family member's device without any manual sync.

7. **Tax handling is correct.** Test: a purchase made in a jurisdiction with a digital goods tax shows the correct tax amount to the user, the correct amount to the developer, and remits the correct amount to the tax authority.

8. **Receipt validation is secure.** Test: receipt forgery attempts are detected; expired receipts are flagged; receipts from other apps are rejected.

## References

- LLP 0002: Expose OS Architecture
- LLP 0004: Architecture Principles ("your device, your rules")
- LLP 0009: Signed Content-Addressed App Bundles
- LLP 0020: App Trust and Developer Identity
- LLP 0021: Capability Broker and System Service Model
- LLP 0022: Cross-Device Continuity
- LLP 0061: iOS Source Compatibility Layer (UIKitCompat)
- LLP 0068: OTA System Updates (key hierarchy for receipt signing)
- LLP 0075: Game Engine Support Strategy (companion RFC)
- LLP 0119: Developer-Owned iOS Source Porting Strategy
- Apple StoreKit documentation: https://developer.apple.com/documentation/storekit
- Apple StoreKit 2: https://developer.apple.com/documentation/storekit/in-app_purchase/implementing_a_store_in_your_app_using_the_storekit_api
- Google Play Billing Library: https://developer.android.com/google/play/billing
- Stripe pricing: https://stripe.com/pricing
- Epic Games v. Apple case background (public information)
- Digital Markets Act (EU) on alternative payment processors
