import streamlit as st
import google.generativeai as genai
import re
import os
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# Configure Gemini API
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-pro')

def parse_keywords(keywords_input):
    """
    Parse keywords input to handle multi-word phrases.
    Assumes keywords in quotes are single phrases, otherwise splits by comma.
    Example: 'harmony in diversity, "artificial intelligence", learning'
    Returns: ['harmony in diversity', 'artificial intelligence', 'learning']
    """
    # First, handle quoted phrases
    phrases = []
    remaining_text = keywords_input
    quote_pattern = r'"([^"]*)"'
    
    # Extract quoted phrases first
    quoted_matches = re.finditer(quote_pattern, keywords_input)
    for match in quoted_matches:
        phrases.append(match.group(1))
        remaining_text = remaining_text.replace(match.group(0), '')
    
    # Handle remaining text (split by comma and clean up)
    remaining_keywords = [k.strip() for k in remaining_text.split(',') if k.strip()]
    
    # Combine both quoted and unquoted keywords
    all_keywords = phrases + remaining_keywords
    
    # Remove empty strings and duplicates while preserving order
    return list(dict.fromkeys(k for k in all_keywords if k))

def highlight_keywords(story, keywords):
    """Highlight keywords in the story using markdown bold syntax."""
    highlighted_story = story
    
    # Sort keywords by length (descending) to handle longer phrases first
    sorted_keywords = sorted(keywords, key=len, reverse=True)
    
    for keyword in sorted_keywords:
        if keyword:
            # Escape special regex characters in the keyword
            escaped_keyword = re.escape(keyword)
            pattern = re.compile(f'({escaped_keyword})', re.IGNORECASE)
            highlighted_story = pattern.sub(r'**\1**', highlighted_story)
    
    return highlighted_story

def generate_story(keywords, style="normal", length="medium"):
    """Generate a story using Gemini API with specified style and length."""
    style_prompts = {
        "normal": "Create a simple and memorable",
        "funny": "Create a humorous and entertaining",
        "dramatic": "Create a dramatic and intense",
        "poetic": "Create a poetic and lyrical",
        "mysterious": "Create a mysterious and intriguing",
        "educational": "Create an educational and informative",
        "sci-fi": "Create a science fiction"
    }
    
    length_prompts = {
        "short": "2-3 line",
        "medium": "4-6 line",
        "long": "8-10 line"
    }
    
    # Format keywords for prompt
    formatted_keywords = ', '.join(f'"{k}"' if ' ' in k else k for k in keywords)
    
    base_prompt = f"""{style_prompts.get(style, style_prompts['normal'])} {length_prompts.get(length, "medium")} story that 
    naturally incorporates these keywords/phrases: {formatted_keywords}.
    Treat each keyword/phrase as a complete concept, even if it contains multiple words.
    Make the story engaging and easy to remember. Include a moral or key takeaway at the end."""
    
    try:
        response = model.generate_content(base_prompt)
        return response.text
    except Exception as e:
        return f"Error generating story: {str(e)}"

def analyze_story_sentiment(story):
    """Analyze the sentiment and themes of the story."""
    prompt = f"""Analyze this story and provide:
    1. Main emotion/mood (one word)
    2. Key themes (comma-separated)
    3. Complexity level (simple/moderate/complex)
    
    Story: {story}
    
    Format response as: emotion|themes|complexity"""
    
    try:
        response = model.generate_content(prompt)
        emotion, themes, complexity = response.text.strip().split('|')
        return emotion.strip(), themes.strip(), complexity.strip()
    except:
        return "Unknown", "None detected", "Unknown"

def main():
    st.set_page_config(
        page_title="Story Generator Pro",
        page_icon="📚",
        layout="wide"
    )
    
    # Title and description
    st.title("📚 Memori")
    st.markdown("""
    """)
    
    # Create columns for inputs
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    
    with col1:
        keywords_input = st.text_input(
            "Enter keywords/phrases",
            placeholder='"harmony in diversity", innovation, "artificial intelligence"',
            help='Use quotes for multi-word phrases: "harmony in diversity"'
        )
    
    with col2:
        story_style = st.selectbox(
            "Story Style",
            ["normal", "funny", "dramatic", "poetic", "mysterious", "educational", "sci-fi"]
        )
    
    with col3:
        story_length = st.selectbox(
            "Story Length",
            ["short", "medium", "long"]
        )
    
    with col4:
        num_stories = st.number_input(
            "Number of variations",
            min_value=1,
            max_value=5,
            value=1
        )
    
    # Generate button
    if st.button("Generate Stories", type="primary"):
        if keywords_input:
            keywords = parse_keywords(keywords_input)
            
            if not keywords:
                st.error("Please enter valid keywords.")
                return
            
            # Show parsed keywords
            st.info(f"Parsed keywords/phrases: {', '.join(f'"{k}"' if ' ' in k else k for k in keywords)}")
            
            # Progress bar
            progress_bar = st.progress(0)
            
            # Generate stories
            for i in range(num_stories):
                with st.container():
                    st.subheader(f"Story Variation {i+1}")
                    
                    # Generate and display story
                    story = generate_story(keywords, story_style, story_length)
                    highlighted_story = highlight_keywords(story, keywords)
                    st.markdown(highlighted_story)
                    
                    # Story analysis
                    emotion, themes, complexity = analyze_story_sentiment(story)
                    
                    # Create columns for analysis display
                    anal_col1, anal_col2, anal_col3 = st.columns(3)
                    
                    with anal_col1:
                        st.metric("Main Emotion", emotion)
                    
                    with anal_col2:
                        st.metric("Complexity", complexity)
                    
                    with anal_col3:
                        st.write("Key Themes")
                        st.info(themes)
                    
                    # Story rating
                    rating = st.slider(
                        "Rate this story",
                        1, 5, 3,
                        key=f"rating_{i}"
                    )
                    
                    # Download button for this story
                    story_text = f"""Generated Story ({datetime.now().strftime('%Y-%m-%d %H:%M:%S')})
Keywords/Phrases: {', '.join(keywords)}
Style: {story_style}
Length: {story_length}
Rating: {'⭐' * rating}

{story}

Analysis:
- Emotion: {emotion}
- Themes: {themes}
- Complexity: {complexity}
"""
                    st.download_button(
                        label="Download this story",
                        data=story_text,
                        file_name=f"story_{i+1}.txt",
                        mime="text/plain",
                        key=f"download_{i}"
                    )
                    
                    st.divider()
                
                # Update progress
                progress_bar.progress((i + 1) / num_stories)
            
            # Success message
            st.success("Stories generated successfully!")
    
    # Footer
    st.markdown("---")
    st.markdown("Made with ❤️ using Streamlit and Google's Gemini AI")

if __name__ == "__main__":
    main()