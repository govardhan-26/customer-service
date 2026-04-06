from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain.agents import create_agent
from langgraph_swarm import create_handoff_tool, create_swarm
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.globals import set_llm_cache
from langchain_community.cache import SQLiteCache

load_dotenv()

set_llm_cache(SQLiteCache(database_path=".langchain_cache.db"))

model = ChatOpenAI(model="gpt-4o")

# In-memory order database (simulates a real data layer)
ORDER_DB = {
    "12345": {"product": "Wireless Headphones", "status": "delivered", "amount": 79.99, "refunded": False},
    "12346": {"product": "USB-C Cable", "status": "shipped", "amount": 12.99, "refunded": False},
    "12347": {"product": "Laptop Stand", "status": "processing", "amount": 45.00, "refunded": False},
}


@tool
def lookup_order(order_id: str) -> str:
    """Look up an order by ID and return its details."""
    order = ORDER_DB.get(order_id)
    if not order:
        return f"Order {order_id} not found in our system."
    return (
        f"Order #{order_id}:\n"
        f"  Product: {order['product']}\n"
        f"  Status: {order['status']}\n"
        f"  Amount: ${order['amount']:.2f}\n"
        f"  Refunded: {'Yes' if order['refunded'] else 'No'}"
    )


@tool
def process_refund(order_id: str, reason: str) -> str:
    """Process a refund for an order. Updates the order status in the database."""
    order = ORDER_DB.get(order_id)
    if not order:
        return f"Refund failed: Order {order_id} not found."
    if order["refunded"]:
        return f"Refund failed: Order {order_id} was already refunded."
    if order["status"] not in ("delivered", "shipped"):
        return f"Refund failed: Order {order_id} is still '{order['status']}' and cannot be refunded yet."
    order["refunded"] = True
    order["status"] = "refunded"
    return (
        f"Refund of ${order['amount']:.2f} processed successfully for Order #{order_id}.\n"
        f"Reason: {reason}\n"
        f"Product: {order['product']}"
    )


sales_agent = create_agent(
    model=model,
    tools=[
        lookup_order,
        create_handoff_tool(agent_name="support", description="Transfer to support for technical issues"),
        create_handoff_tool(agent_name="billing", description="Transfer to billing for payment/refund issues"),
    ],
    name="sales",
    system_prompt="You are a sales agent. Help with orders and product inquiries. Look up orders when asked.",
)

support_agent = create_agent(
    model=model,
    tools=[
        create_handoff_tool(agent_name="sales", description="Transfer to sales for order inquiries"),
        create_handoff_tool(agent_name="billing", description="Transfer to billing for payment issues"),
    ],
    name="support",
    system_prompt="You are a technical support agent. Help with technical problems.",
)

billing_agent = create_agent(
    model=model,
    tools=[
        lookup_order,
        process_refund,
        create_handoff_tool(agent_name="sales", description="Transfer to sales for order inquiries"),
        create_handoff_tool(agent_name="support", description="Transfer to support for technical issues"),
    ],
    name="billing",
    system_prompt=(
        "You are a billing agent. Handle payments, invoices, and refunds. "
        "Always look up the order before processing a refund."
    ),
)

workflow = create_swarm(
    agents=[sales_agent, support_agent, billing_agent],
    default_active_agent="sales",
)

checkpointer = InMemorySaver()
app = workflow.compile(checkpointer=checkpointer)


def chat(message: str, thread_id: str = "default") -> str:
    """Send a message and get a response. Uses thread_id to maintain conversation state."""
    result = app.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"configurable": {"thread_id": thread_id}},
    )
    return result["messages"][-1].content


if __name__ == "__main__":
    thread = "demo-session"
    print(chat("I need a refund for order #12345, the product was defective", thread))
    print(chat("What is the status of order #12346?", thread))
