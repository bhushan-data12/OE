def generate_mock_transcript():
    transcript = """
Meeting Transcript: Product Roadmap alignment
Date: October 24, 2023

Alice: Hi everyone, let's get started. We have a few key items to discuss regarding the Q4 product roadmap. First, the new AI integration feature.
Bob: Yes, I've reviewed the API documentation. We can definitely implement the text summarization module, but there might be a delay with the audio pipeline. We are currently missing the necessary infrastructure for rapid processing.
Alice: How long of a delay are we talking about? 
Bob: Probably an extra two weeks. So instead of mid-November, we're looking at end of November.
Charlie: That's a risk for our launch timeline. We agreed to showcase this to the board early December.
Alice: Okay, Bob, I need you to finalize the backend infrastructure scaling by November 5th. That should give us enough buffer.
Bob: Will do. I'll get that sorted out.
Alice: Great. Decision made: we will push the audio pipeline internal deadline to November 20th but finalize infrastructure by November 5th. Charlie, can you update the marketing materials to reflect the new feature set by next Friday?
Charlie: Sure thing. I will update marketing and PR docs.
Alice: Perfect. So summarization is on track, audio is delayed but managed. Any other risks?
Bob: Just the budget for GPU instances. We need to monitor that closely.
Alice: Noted. I'll review the budget this afternoon and send an email update. Thanks everyone!
"""
    with open("sample_transcript.txt", "w") as f:
        f.write(transcript.strip())
    print("Created sample_transcript.txt")

if __name__ == "__main__":
    generate_mock_transcript()
