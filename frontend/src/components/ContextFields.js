// Same limits as the API (backend/app/core/prompting.py).
const FIELDS = [
    { name: 'location', label: 'Where is it?', example: 'Pike Place Market, Seattle', max: 100 },
    { name: 'objects', label: 'What is in it?', example: 'fish stall, vendor, shoppers', max: 200 },
    { name: 'hints', label: 'What should readers know?', example: 'Photo for an article about local jobs', max: 300 },
];

export default function ContextFields({ value, onChange, story, onStory }) {
    return (
        <>
            {FIELDS.map((field) => (
                <div className="field" key={field.name}>
                    <label htmlFor={field.name}>{field.label}</label>
                    <input
                        id={field.name}
                        type="text"
                        maxLength={field.max}
                        aria-describedby={`${field.name}-example`}
                        value={value[field.name]}
                        onChange={(e) => onChange({ ...value, [field.name]: e.target.value })}
                    />
                    <span className="hint" id={`${field.name}-example`}>
                        Example: {field.example}
                    </span>
                </div>
            ))}
            <label className="check">
                <input type="checkbox" checked={story} onChange={(e) => onStory(e.target.checked)} />
                Also write a short story based on the scene
            </label>
        </>
    );
}
