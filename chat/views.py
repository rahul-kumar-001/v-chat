from django.http import StreamingHttpResponse, HttpResponse
from django.shortcuts import render
import subprocess

def index(request):
    return render(request, 'index.html')

def stream_with_ollama(prompt):
    try:
        process = subprocess.Popen(
            ['wsl', '--exec', 'ollama', 'run', 'gemma:2b', prompt],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1
        )

        def stream():
            empty_count = 0
            answer = ""

            while True:
                char = process.stdout.read(1)
                poll_result = process.poll()

                if char == "":
                    empty_count += 1
                else:
                    empty_count = 0
                    answer += char

                if empty_count >= 2 and poll_result is not None:
                    print("Process finished with return code:", poll_result)
                    break

                if char:
                    yield f"data: {char}\n\n"

            process.stdout.close()
            process.wait()

            if process.returncode != 0:
                stderr = process.stderr.read().strip()
                yield f"data: Error: {stderr}\n\n"

            print("Answer:", answer.strip())
            yield "data: [END]\n\n"

        return iter(stream())

    except Exception as e:
        print(f"Error in stream_with_ollama: {str(e)}")
        def error_stream():
            yield f"data: Error: {str(e)}\n\n"
            yield "data: [END]\n\n"
        return iter(error_stream())

def chat(request):
    if request.method == 'GET':
        prompt = request.GET.get('prompt', '')
        print("Prompt:", prompt)
        if not prompt:
            return HttpResponse("Prompt is required", status=400)

        response = StreamingHttpResponse(stream_with_ollama(prompt), content_type='text/event-stream')
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'  # Prevent buffering by reverse proxies
        return response

    return HttpResponse("Invalid method", status=405)
