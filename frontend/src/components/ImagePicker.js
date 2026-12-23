import { useState } from 'react';

// Same limits as the API, which checks again because a browser can be bypassed.
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_BYTES = 5 * 1024 * 1024;

export default function ImagePicker({ image, onChoose, onProblem }) {
    const [over, setOver] = useState(false);

    const take = (file) => {
        if (!file) return;
        if (!TYPES.includes(file.type)) onProblem('Please choose a JPEG, PNG or WebP image.');
        else if (file.size > MAX_BYTES) onProblem('That image is larger than 5 MB.');
        else onChoose(file);
    };

    return (
        <label
            className={over ? 'picker over' : 'picker'}
            onDragOver={(e) => {
                e.preventDefault();
                setOver(true);
            }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => {
                e.preventDefault();
                setOver(false);
                take(e.dataTransfer.files[0]);
            }}
        >
            <input
                type="file"
                accept={TYPES.join(',')}
                onChange={(e) => {
                    take(e.target.files[0]);
                    e.target.value = ''; // so the same file can be chosen again
                }}
            />
            {/* A preview of a local file: next/image can't optimise it. */}
            {/* eslint-disable-next-line @next/next/no-img-element */}
            {image && <img src={image.url} alt="" />}
            <span className="picker-text">{image ? image.file.name : 'Choose a file or drop it here'}</span>
            <span className="hint">{image ? 'Choose a different image' : 'JPEG, PNG or WebP, up to 5 MB'}</span>
        </label>
    );
}
