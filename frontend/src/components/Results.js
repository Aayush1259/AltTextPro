import { useState } from 'react';

function Mood({ mood }) {
    if (!mood) return <p>The model gave no readable mood for this image.</p>;
    const { dominant_emotion: emotion, sentiment_score: score, emotional_elements: elements } = mood;
    return (
        <dl>
            {emotion && (
                <div>
                    <dt>Main feeling</dt>
                    <dd>{emotion}</dd>
                </div>
            )}
            {typeof score === 'number' && (
                <div>
                    <dt>Score, from −1 (negative) to 1 (positive)</dt>
                    <dd>{score.toFixed(2)}</dd>
                </div>
            )}
            {elements?.length > 0 && (
                <div>
                    <dt>What suggests it</dt>
                    <dd>{elements.join(', ')}</dd>
                </div>
            )}
        </dl>
    );
}

export default function Results({ result, imageUrl, headingRef }) {
    const [altText, setAltText] = useState(result.caption || '');
    const [copied, setCopied] = useState('');

    const copy = async () => {
        try {
            await navigator.clipboard.writeText(altText);
            setCopied('Copied.');
        } catch {
            setCopied('Could not copy. Select the text and copy it yourself.');
        }
    };

    const given = Object.values(result.metadata || {}).filter(Boolean);

    return (
        <section aria-labelledby="results">
            <h2 id="results" ref={headingRef} tabIndex={-1}>
                3. Check the draft
            </h2>
            <div className="check-first">
                <p>
                    <strong>AI wrote this, and it can be wrong while sounding sure.</strong> Compare it with the image:
                </p>
                <ul>
                    <li>Is everything it mentions really in the image?</li>
                    <li>Did it guess a place, a job, a feeling or a relationship?</li>
                    <li>Is the thing your readers need missing?</li>
                </ul>
            </div>

            <div className="card draft">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={imageUrl} alt={altText} />
                <div>
                    <label htmlFor="alt-text">
                        <h3>Caption, your alt text draft</h3>
                    </label>
                    <textarea
                        id="alt-text"
                        rows={5}
                        value={altText}
                        onChange={(e) => {
                            setAltText(e.target.value);
                            setCopied('');
                        }}
                    />
                    <p className="hint">{altText.length} characters. Edit it until it is right.</p>
                    <button type="button" onClick={copy}>
                        Copy alt text
                    </button>{' '}
                    <span role="status">{copied}</span>
                </div>
            </div>

            <div className="card">
                <h3>Context</h3>
                <p>{result.original_context}</p>
                <p className="hint">
                    {given.length ? `You told it: ${given.join('; ')}` : 'You gave no extra context, so this comes from the image alone.'}
                </p>
            </div>
            <div className="card">
                <h3>Full description</h3>
                <p className="hint">Rewritten from the context above, so any mistake there carries over.</p>
                <p>{result.enhanced_context}</p>
            </div>
            <div className="card">
                <h3>Mood</h3>
                <p className="hint">Read from the description’s words, not from the image.</p>
                <Mood mood={result.sentiment_analysis} />
            </div>
            {result.story && (
                <div className="card">
                    <h3>Story</h3>
                    <p className="hint">Fiction. Don’t use it as alt text.</p>
                    <p>{result.story}</p>
                </div>
            )}
        </section>
    );
}
