\# Activity 6 – API Gateway and Microservices Best Practices



\## 1. What is an API Gateway?



An API Gateway acts as a single entry point between the client application and multiple microservices.



\### Functions of API Gateway

1\. Provides a single entry point for clients.

2\. Routes requests to the appropriate service.

3\. Supports authentication.

4\. Provides rate limiting.



\### Example

When a customer places an order, the API Gateway routes the request to the Order Service.



\## 2. Five Microservices Best Practices



1\. \*\*Single Responsibility:\*\* Each service should perform one specific business function.

2\. \*\*Loose Coupling:\*\* Services should communicate without being tightly dependent on each other.

3\. \*\*Independent Deployment:\*\* Each service should be deployable separately.

4\. \*\*Fault Isolation:\*\* Failure in one service should not affect the entire application.

5\. \*\*Independent Scaling:\*\* Individual services can be scaled based on demand.



\## Result



The role of an API Gateway and five microservices best practices were identified and documented.

