import { useEffect, useState } from "react";
import { api } from "./api";
import "./App.css";

const money = (paise) =>
    new Intl.NumberFormat("en-IN", {
        style: "currency",
        currency: "INR"
    }).format(paise / 100);

function toPaise(value) {
    const match = String(value).trim().match(/^(\d+)(?:\.(\d{1,2}))?$/);

    if (!match) {
        throw new Error("Enter a valid amount with up to two decimal places");
    }

    const amount =
        Number(match[1]) * 100 +
        Number((match[2] || "").padEnd(2, "0"));

    if (!Number.isSafeInteger(amount) || amount <= 0) {
        throw new Error("Enter a valid positive amount");
    }

    return amount;
}


// TRIP CREATION

function CreateTrip({ onCreate, busy }) {
    const [name, setName] = useState("");
    const [members, setMembers] = useState("");

    async function submit(event) {
        event.preventDefault();

        const success = await onCreate({
            name,
            participants: members
                .split(",")
                .map((person) => person.trim())
                .filter(Boolean)
        });

        if (success) {
            setName("");
            setMembers("");
        }
    }

    return (
        <section className="panel">
            <h2>Create a trip</h2>

            <form onSubmit={submit}>
                <label>Trip name</label>
                <input
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="e.g. Arunachal Trip"
                />

                <label>Participants</label>
                <textarea
                    required
                    value={members}
                    onChange={(e) => setMembers(e.target.value)}
                    placeholder="Aarav, Bhavya, Charan, Diya"
                />

                <small>Separate each name with a comma.</small>

                <button disabled={busy} className="primary">
                    Create trip
                </button>
            </form>
        </section>
    );
}


// FINANCIAL DASHBOARD

function Dashboard({ data, repayments, setPage }) {
    const outstanding = data.balances.reduce(
        (total, person) => total + Math.max(0, person.net_paise),
        0
    );

    const repaid = repayments.reduce(
        (total, payment) => total + payment.amount_paise,
        0
    );

    const stats = [
        ["Total expenditure", money(data.total_expense_paise)],
        ["Outstanding debt", money(outstanding)],
        ["Participants", data.participant_count],
        ["Total repaid", money(repaid)]
    ];

    return (
        <>
            <div className="stats">
                {stats.map(([label, value]) => (
                    <div className="stat-card" key={label}>
                        <span>{label}</span>
                        <strong>{value}</strong>
                    </div>
                ))}
            </div>

            <section className="panel">
                <div className="section-heading">
                    <h2>Group balances</h2>

                    <button
                        className="primary"
                        onClick={() => setPage("add")}
                    >
                        + Add expense
                    </button>
                </div>

                <div className="table-wrap">
                    <table>
                        <thead>
                            <tr>
                                <th>Participant</th>
                                <th>Paid</th>
                                <th>Own share</th>
                                <th>Net balance</th>
                            </tr>
                        </thead>

                        <tbody>
                            {data.balances.map((person) => (
                                <tr key={person.id}>
                                    <td>
                                        <div className="person">
                                            <span className="avatar">
                                                {person.name[0]}
                                            </span>
                                            {person.name}
                                        </div>
                                    </td>

                                    <td>{money(person.paid_paise)}</td>
                                    <td>{money(person.share_paise)}</td>

                                    <td className={
                                        person.net_paise > 0
                                            ? "positive"
                                            : person.net_paise < 0
                                                ? "negative"
                                                : "muted"
                                    }>
                                        {person.net_paise > 0 ? "+" : ""}
                                        {money(person.net_paise)}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </section>

            <button
                className="secondary"
                onClick={() => setPage("settle")}
            >
                View settlement plan →
            </button>
        </>
    );
}


// PARTICIPANT SELECTOR

function MemberSelector({ members, selected, onChange }) {
    function toggle(id) {
        onChange(
            selected.includes(id)
                ? selected.filter((value) => value !== id)
                : [...selected, id]
        );
    }

    return (
        <div className="member-options">
            {members.map((person) => (
                <label className="member-option" key={person.id}>
                    <input
                        type="checkbox"
                        checked={selected.includes(person.id)}
                        onChange={() => toggle(person.id)}
                    />
                    {person.name}
                </label>
            ))}
        </div>
    );
}


// EXPENSE ENTRY

function AddExpense({ trip, onSave, busy }) {
    const allIds = trip.participants.map((person) => person.id);

    const [mode, setMode] = useState("equal");
    const [description, setDescription] = useState("");
    const [payer, setPayer] = useState(allIds[0]);
    const [amount, setAmount] = useState("");
    const [selected, setSelected] = useState(allIds);
    const [error, setError] = useState("");

    function newItem() {
        return {
            id: crypto.randomUUID(),
            name: "",
            price: "",
            gst: "0",
            participants: [...allIds]
        };
    }

    const [items, setItems] = useState(() => [newItem()]);

    function updateItem(id, field, value) {
        setItems((previous) =>
            previous.map((item) =>
                item.id === id
                    ? { ...item, [field]: value }
                    : item
            )
        );
    }

    async function submit(event) {
        event.preventDefault();
        setError("");

        try {
            if (mode === "itemized") {
                await onSave(
                    `/trips/${trip.id}/itemized-expenses`,
                    {
                        description,
                        payer_id: Number(payer),
                        items: items.map((item) => ({
                            name: item.name,
                            price_paise: toPaise(item.price),
                            gst_rate: Number(item.gst),
                            participants: item.participants
                        }))
                    }
                );
            } else {
                await onSave(
                    `/trips/${trip.id}/expenses`,
                    {
                        description,
                        amount_paise: toPaise(amount),
                        payer_id: Number(payer),
                        participant_ids:
                            mode === "equal" ? allIds : selected
                    }
                );
            }
        } catch (error) {
            setError(error.message);
        }
    }

    return (
        <section className="panel">
            <h2>Add expense</h2>

            <div className="tabs">
                {[
                    ["equal", "Equal split"],
                    ["subset", "Subset split"],
                    ["itemized", "Itemized + GST"]
                ].map(([value, label]) => (
                    <button
                        key={value}
                        className={mode === value ? "active" : ""}
                        onClick={() => setMode(value)}
                    >
                        {label}
                    </button>
                ))}
            </div>

            {error && <p className="error">{error}</p>}

            <form onSubmit={submit}>
                <label>Description</label>
                <input
                    required
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Cab, restaurant, hotel..."
                />

                <label>Paid by</label>
                <select
                    value={payer}
                    onChange={(e) => setPayer(e.target.value)}
                >
                    {trip.participants.map((person) => (
                        <option key={person.id} value={person.id}>
                            {person.name}
                        </option>
                    ))}
                </select>

                {mode !== "itemized" ? (
                    <>
                        <label>Amount (₹)</label>
                        <input
                            required
                            type="number"
                            min="0.01"
                            step="0.01"
                            value={amount}
                            onChange={(e) => setAmount(e.target.value)}
                            placeholder="0.00"
                        />

                        {mode === "subset" && (
                            <>
                                <label>Split among</label>

                                <MemberSelector
                                    members={trip.participants}
                                    selected={selected}
                                    onChange={setSelected}
                                />
                            </>
                        )}

                        {mode === "equal" && (
                            <small>
                                Shared among all {allIds.length} participants.
                            </small>
                        )}
                    </>
                ) : (
                    <>
                        <h3>Bill items</h3>

                        {items.map((item, index) => (
                            <div className="bill-item" key={item.id}>
                                <div className="section-heading">
                                    <strong>Item {index + 1}</strong>

                                    <button
                                        type="button"
                                        className="danger-button"
                                        disabled={items.length === 1}
                                        onClick={() =>
                                            setItems(items.filter(
                                                (value) => value.id !== item.id
                                            ))
                                        }
                                    >
                                        Remove
                                    </button>
                                </div>

                                <label>Item name</label>
                                <input
                                    required
                                    value={item.name}
                                    onChange={(e) =>
                                        updateItem(item.id, "name", e.target.value)
                                    }
                                />

                                <div className="form-grid">
                                    <div>
                                        <label>Price before GST (₹)</label>
                                        <input
                                            required
                                            type="number"
                                            min="0.01"
                                            step="0.01"
                                            value={item.price}
                                            onChange={(e) =>
                                                updateItem(
                                                    item.id,
                                                    "price",
                                                    e.target.value
                                                )
                                            }
                                        />
                                    </div>

                                    <div>
                                        <label>GST (%)</label>
                                        <input
                                            required
                                            type="number"
                                            min="0"
                                            max="100"
                                            step="1"
                                            value={item.gst}
                                            onChange={(e) =>
                                                updateItem(
                                                    item.id,
                                                    "gst",
                                                    e.target.value
                                                )
                                            }
                                        />
                                    </div>
                                </div>

                                <label>Consumed by</label>

                                <MemberSelector
                                    members={trip.participants}
                                    selected={item.participants}
                                    onChange={(ids) =>
                                        updateItem(item.id, "participants", ids)
                                    }
                                />
                            </div>
                        ))}

                        <button
                            type="button"
                            className="secondary"
                            onClick={() =>
                                setItems((previous) => [...previous, newItem()])
                            }
                        >
                            + Add item
                        </button>
                    </>
                )}

                <button className="primary" disabled={busy}>
                    {busy ? "Saving..." : "Save expense"}
                </button>
            </form>
        </section>
    );
}


// EXPENSE HISTORY

function History({ expenses }) {
    return (
        <section className="panel">
            <h2>Expense history</h2>

            {expenses.length === 0 && (
                <p className="muted">No expenses yet.</p>
            )}

            {expenses.map((expense) => (
                <details className="expense-card" key={expense.id}>
                    <summary>
                        <div>
                            <strong>{expense.description}</strong>
                            <small>
                                Paid by {expense.payer} · {expense.expense_type}
                            </small>
                        </div>

                        <strong>{money(expense.amount_paise)}</strong>
                    </summary>

                    <h3>Individual shares</h3>

                    {expense.participants.map((person) => (
                        <div className="list-row" key={person.id}>
                            <span>{person.name}</span>
                            <strong>{money(person.share_paise)}</strong>
                        </div>
                    ))}

                    {!!expense.items?.length && (
                        <>
                            <h3>Itemized bill</h3>

                            {expense.items.map((item) => (
                                <div className="list-row" key={item.id}>
                                    <div>
                                        <strong>{item.name}</strong>
                                        <small>
                                            {item.gst_rate}% GST · Tax{" "}
                                            {money(item.gst_paise)}
                                        </small>
                                    </div>

                                    <strong>{money(item.total_paise)}</strong>
                                </div>
                            ))}
                        </>
                    )}
                </details>
            ))}
        </section>
    );
}


// REPAYMENT FORM

function RepaymentForm({ transaction, tripId, onSave, busy }) {
    const [amount, setAmount] = useState(
        (transaction.amount_paise / 100).toFixed(2)
    );

    const [error, setError] = useState("");

    async function submit(event) {
        event.preventDefault();
        setError("");

        try {
            const paise = toPaise(amount);

            if (paise > transaction.amount_paise) {
                throw new Error("Amount exceeds suggested payment");
            }

            await onSave(`/trips/${tripId}/repayments`, {
                sender_id: transaction.from_id,
                receiver_id: transaction.to_id,
                amount_paise: paise
            });
        } catch (error) {
            setError(error.message);
        }
    }

    return (
        <div className="settlement-card">
            <div className="section-heading">
                <strong>
                    {transaction.from_name} → {transaction.to_name}
                </strong>

                <strong className="positive">
                    {money(transaction.amount_paise)}
                </strong>
            </div>

            <form className="repayment-form" onSubmit={submit}>
                <input
                    aria-label="Repayment amount in rupees"
                    required
                    type="number"
                    min="0.01"
                    max={transaction.amount_paise / 100}
                    step="0.01"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                />

                <button className="primary" disabled={busy}>
                    Record repayment
                </button>
            </form>

            {error && <p className="error">{error}</p>}
        </div>
    );
}


// SETTLEMENT SCREEN

function Settlements({ data, repayments, tripId, onSave, busy }) {
    return (
        <>
            <section className="panel">
                <h2>Settle up</h2>

                <p className="muted">
                    {data.transaction_count} suggested transfers
                </p>

                <small>
                    Recording a repayment updates the ledger.
                    It does not transfer money.
                </small>

                {data.transactions.length === 0 && (
                    <p className="positive">Everyone is settled!</p>
                )}

                {data.transactions.map((transaction) => (
                    <RepaymentForm
                        key={`${transaction.from_id}-${transaction.to_id}-${transaction.amount_paise}`}
                        transaction={transaction}
                        tripId={tripId}
                        onSave={onSave}
                        busy={busy}
                    />
                ))}
            </section>

            <section className="panel">
                <h2>Repayment history</h2>

                {repayments.length === 0 && (
                    <p className="muted">No repayments recorded.</p>
                )}

                {repayments.map((payment) => (
                    <div className="list-row" key={payment.id}>
                        <span>
                            {payment.sender_name} → {payment.receiver_name}
                        </span>

                        <strong className="positive">
                            {money(payment.amount_paise)}
                        </strong>
                    </div>
                ))}
            </section>
        </>
    );
}


// MAIN APPLICATION

export default function App() {
    const [trips, setTrips] = useState([]);
    const [tripId, setTripId] = useState(null);
    const [page, setPage] = useState("overview");
    const [details, setDetails] = useState(null);
    const [version, setVersion] = useState(0);
    const [busy, setBusy] = useState(false);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");

    const trip = trips.find((value) => value.id === tripId);

    useEffect(() => {
        let active = true;

        api("/trips")
            .then((data) => {
                if (!active) return;

                setTrips(data);

                setTripId((previous) =>
                    data.some((value) => value.id === previous)
                        ? previous
                        : data[0]?.id ?? null
                );
            })
            .catch((error) => {
                if (active) setError(error.message);
            });

        return () => {
            active = false;
        };
    }, [version]);

    useEffect(() => {
        if (tripId === null) return;

        let active = true;

        Promise.all([
            api(`/trips/${tripId}/dashboard`),
            api(`/trips/${tripId}/expenses`),
            api(`/trips/${tripId}/settlements`),
            api(`/trips/${tripId}/repayments`)
        ])
            .then(([dashboard, expenses, settlements, repayments]) => {
                if (active) {
                    setDetails({
                        tripId,
                        dashboard,
                        expenses,
                        settlements,
                        repayments
                    });
                }
            })
            .catch((error) => {
                if (active) setError(error.message);
            });

        return () => {
            active = false;
        };
    }, [tripId, version]);

    async function createTrip(body) {
        setBusy(true);
        setError("");
        setMessage("");

        try {
            const created = await api("/trips", "POST", body);

            setTripId(created.id);
            setVersion((previous) => previous + 1);
            setPage("overview");
            setMessage("Trip created successfully");

            return true;
        } catch (error) {
            setError(error.message);
            return false;
        } finally {
            setBusy(false);
        }
    }

    async function save(path, body) {
        setBusy(true);
        setError("");
        setMessage("");

        try {
            await api(path, "POST", body);

            setVersion((previous) => previous + 1);
            setMessage("Saved successfully");
            setPage("overview");

            return true;
        } catch (error) {
            setError(error.message);
            return false;
        } finally {
            setBusy(false);
        }
    }

    const ready = details && details.tripId === tripId;

    return (
        <div className="app-layout">

            <aside className="sidebar">
                <div className="brand">
                    <div className="brand-icon">₹</div>

                    <div>
                        <strong>PaisaFlow</strong>
                        <small>Split smart. Settle simple.</small>
                    </div>
                </div>

                <div className="sidebar-label">YOUR TRIPS</div>

                {trips.map((value) => (
                    <button
                        key={value.id}
                        className={`trip-button ${
                            value.id === tripId ? "selected" : ""
                        }`}
                        onClick={() => {
                            setTripId(value.id);
                            setPage("overview");
                            setError("");
                            setMessage("");
                        }}
                    >
                        {value.name}
                    </button>
                ))}

                <button
                    className="new-trip"
                    onClick={() => setPage("create")}
                >
                    + New trip
                </button>

                <div className="sidebar-label">WORKSPACE</div>

                {[
                    ["overview", "Overview"],
                    ["add", "Add expense"],
                    ["history", "Expense history"],
                    ["settle", "Settle up"]
                ].map(([value, label]) => (
                    <button
                        key={value}
                        disabled={!trip}
                        className={`nav-button ${
                            page === value ? "selected" : ""
                        }`}
                        onClick={() => setPage(value)}
                    >
                        {label}
                    </button>
                ))}
            </aside>

            <main>
                <header className="page-header">
                    <div>
                        <small>YOUR WORKSPACE</small>

                        <h1>
                            {page === "create"
                                ? "New trip"
                                : trip?.name || "My trips"}
                        </h1>
                    </div>

                    <button
                        className="secondary"
                        onClick={() => setVersion((previous) => previous + 1)}
                    >
                        Refresh
                    </button>
                </header>

                {error && <div className="error">{error}</div>}
                {message && <div className="success">{message}</div>}

                {page === "create" || !trip ? (
                    <CreateTrip onCreate={createTrip} busy={busy} />
                ) : !ready ? (
                    <p className="muted">Loading trip...</p>
                ) : (
                    <>
                        {page === "overview" && (
                            <Dashboard
                                data={details.dashboard}
                                repayments={details.repayments}
                                setPage={setPage}
                            />
                        )}

                        {page === "add" && (
                            <AddExpense
                                key={tripId}
                                trip={trip}
                                onSave={save}
                                busy={busy}
                            />
                        )}

                        {page === "history" && (
                            <History expenses={details.expenses} />
                        )}

                        {page === "settle" && (
                            <Settlements
                                data={details.settlements}
                                repayments={details.repayments}
                                tripId={tripId}
                                onSave={save}
                                busy={busy}
                            />
                        )}
                    </>
                )}
            </main>
        </div>
    );
}