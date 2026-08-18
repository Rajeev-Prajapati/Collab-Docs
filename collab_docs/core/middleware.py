import time

class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Record start time
        start_time = time.perf_counter()

        # Process the request
        response = self.get_response(request)

        # Record end time
        end_time = time.perf_counter()

        # Calculate time taken in milliseconds
        time_taken = (end_time - start_time) * 1000

        # Print request details
        print(
            f"{request.method} "
            f"{request.path} "
            f"{response.status_code} "
            f"{time_taken:.2f} ms"
        )

        return response