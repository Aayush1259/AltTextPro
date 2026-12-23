import { useEffect, useRef, useState } from 'react';
import Head from 'next/head';
import ContextFields from '@/components/ContextFields';
import ImagePicker from '@/components/ImagePicker';
import Results from '@/components/Results';
import { processImage } from '@/utils/api';

const PAPER = 'https://doi.org/10.32628/CSEIT25111238';
const NO_CONTEXT = { location: '', objects: '', hints: '' };

export default function Home() {
    const [image, setImage] = useState(null); // { file, url }
    const [context, setContext] = useState(NO_CONTEXT);
    const [story, setStory] = useState(false);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState('');
    const [result, setResult] = useState(null);
    const resultsHeading = useRef(null);

    // Release each preview when it is replaced or the page closes.
    useEffect(() => () => image && URL.revokeObjectURL(image.url), [image]);

    // Move screen readers and keyboard users to the new results.
    useEffect(() => {
        if (result) resultsHeading.current?.focus();
    }, [result]);

    const chooseImage = (file) => {
        setError('');
        setResult(null);
        setImage({ file, url: URL.createObjectURL(file) });
    };

    const describe = async (event) => {
        event.preventDefault();
        if (!image) {
            setError('Choose an image first.');
            return;
        }
        const form = new FormData();
        form.append('image', image.file);
        Object.entries(context).forEach(([name, value]) => value.trim() && form.append(name, value.trim()));
        if (story) form.append('story', '1');

        setBusy(true);
        setError('');
        setResult(null);
        try {
            setResult(await processImage(form));
        } catch (problem) {
            setError(problem.message);
        } finally {
            setBusy(false);
        }
    };

    return (
        <>
            <Head>
                <title>AltTextPro: image descriptions that use context</title>
                <meta name="description" content="Draft alt text for an image, using what you know about it." />
                <meta name="viewport" content="width=device-width, initial-scale=1" />
            </Head>
            <header className="top">
                <strong>AltTextPro</strong>
                <a href={PAPER}>Read the paper</a>
            </header>
            <main>
                <h1>Describe an image for people who can’t see it</h1>
                <p className="lead">
                    A photo alone doesn’t say where it was taken or why it matters. Add what you know, get a draft,
                    then check it yourself.
                </p>

                <form onSubmit={describe} noValidate>
                    <fieldset disabled={busy}>
                        <section className="card">
                            <h2>1. Choose an image</h2>
                            <ImagePicker image={image} onChoose={chooseImage} onProblem={setError} />
                        </section>
                        <section className="card">
                            <h2>
                                2. Add what you know <span className="optional">(optional)</span>
                            </h2>
                            <ContextFields value={context} onChange={setContext} story={story} onStory={setStory} />
                            <button className="primary" type="submit">
                                {busy ? 'Writing…' : 'Write a description'}
                            </button>
                        </section>
                    </fieldset>
                </form>

                <div role="alert">{error && <p className="error">{error}</p>}</div>
                <div role="status">
                    {busy && (
                        <p className="working">
                            Writing the caption, the scene, the full description and the mood. This takes several
                            seconds.
                        </p>
                    )}
                </div>

                {result && <Results result={result} imageUrl={image.url} headingRef={resultsHeading} />}
            </main>
            <footer>
                <p>
                    Your image is sent to an AI model through Hugging Face. This app doesn’t store it. Don’t upload
                    private photos.
                </p>
                <p>
                    Built from <a href={PAPER}>From Alt-text to Real Context</a> by V. Patel, A. Modi, H. Mistry,
                    A. Mishra, R. Upadhyay and A. Shah (2025).
                </p>
            </footer>
        </>
    );
}
