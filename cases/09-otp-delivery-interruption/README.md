# OTP Delivery Interruption Across Email and SMS

> One-time passwords stopped reaching users through both configured delivery channels after previously successful delivery.

## Portfolio Snapshot

| Area | Detail |
|---|---|
| Status | Closed |
| Product area | OTP-protected authentication and account actions |
| Business risk | Users cannot complete protected workflows |
| Evidence used | Last successful receipt, repeated email non-delivery, and repeated SMS non-delivery |

## Incident

After a previously confirmed successful receipt, OTPs stopped arriving through both email and SMS.

Testing both channels was important because it reduced the likelihood of treating the incident as one inbox, device, or telecom-provider problem and directed investigation toward the shared generation and dispatch flow.

## My QA Contribution

- Reproduced non-delivery through both configured channels
- Compared the failure with the last confirmed successful receipt
- Separated generation, dispatch, provider acceptance, delivery, and validation stages
- Identified the shared-path risk without assuming two independent channel failures
- Covered resend, cooldown, expiry, attempt limits, and recovery behavior

## Expected and Actual Behavior

| Expected | Actual |
|---|---|
| A valid OTP request generates and sends one code through the selected channel. | No usable code was received through email or SMS. |
| The UI gives accurate delivery and retry feedback. | A request could appear complete without a code reaching the user. |
| Resend and expiry controls preserve security without blocking legitimate users. | The incident prevented users from completing the protected action. |

## Selected Test Coverage

| Scenario | Coverage Type | Expected Result |
|---|---|---|
| Valid email OTP request | Positive | One valid code is received within the expected delivery window. |
| Valid SMS OTP request | Positive | One valid code is received within the expected delivery window. |
| Resend before cooldown ends | Negative | The request is blocked or queued according to policy. |
| Multiple resend requests | Edge | Only the latest allowed code remains valid. |
| Expired code | Boundary | Submission is rejected with a clear recovery action. |
| Incorrect code and attempt limit | Security | Attempts are counted and throttled safely. |
| Delivery provider unavailable | Recovery | Failure is visible, traceable, and recoverable without false success. |

## Outcome

OTP delivery was restored, the affected channels were retested successfully, and the case was closed.

## Portfolio Reproduction

The mock supplier walks the flow rather than reporting a non-delivery: a code is requested on two channels, dispatched, resent inside and after the cooldown, left to expire, and finally locked by the attempt limit. Both channels go through one dispatch step, which is why the defect takes them down together.

| Item | Detail |
|---|---|
| Endpoints | `POST /otp/request`, `POST /otp/<request_id>/resend`, `POST /otp/<request_id>/verify`, `POST /test/clock` |
| Seeded defect | `DEF-008` |
| Test | `tests/test_otp_scenario.py::test_a_code_reaches_both_channels_and_the_limits_hold` |
| What the mock does | The code is generated, but the shared dispatch step fails, so email and SMS both report a dispatch failure and nothing arrives. |
| What a correct service does | Dispatches the code on every configured channel and reports a channel failure as a failure rather than a silent non-delivery. |

The scenario test walks these steps in order:

1. `POST /otp/request` for both channels and read the delivery report for each one.
2. Confirm both channels carry the code, so neither failed on its own.
3. `POST /otp/<request_id>/resend` immediately, which must be refused with a cooldown and a wait time.
4. `POST /test/clock` past the cooldown, then resend, which must go out on both channels again.
5. `POST /test/clock` past the expiry, then verify, which must be refused as expired.
6. Three wrong codes, which must end in a lockout, and the correct code must not unlock it.

## Skills Demonstrated

Authentication testing, multi-channel validation, lifecycle analysis, negative and boundary testing, security controls, recovery testing, and retesting.
